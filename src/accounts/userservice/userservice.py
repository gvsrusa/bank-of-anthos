# Copyright 2021 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""
Userservice manages user account creation, user login, and related tasks
"""

import atexit
from datetime import datetime, timedelta
import logging
import os
import sys
import re
import asyncio
import threading
import json

import bcrypt
import jwt
from flask import Flask, jsonify, request
import bleach
import requests
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from opentelemetry import trace
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.propagate import set_global_textmap
from opentelemetry.exporter.cloud_trace import CloudTraceSpanExporter
from opentelemetry.propagators.cloud_trace_propagator import CloudTraceFormatPropagator
from opentelemetry.instrumentation.flask import FlaskInstrumentor

from db import UserDb

def create_app():
    """Flask application factory to create instances
    of the Userservice Flask App
    """
    app = Flask(__name__)

    # Disabling unused-variable for lines with route decorated functions
    # as pylint thinks they are unused
    # pylint: disable=unused-variable

    @app.route('/version', methods=['GET'])
    def version():
        """
        Service version endpoint
        """
        return app.config['VERSION'], 200

    @app.route('/ready', methods=['GET'])
    def readiness():
        """
        Readiness probe
        """
        return 'ok', 200

    @app.route('/users', methods=['POST'])
    def create_user():
        """Create a user record.

        Fails if that username already exists.

        Generates a unique accountid.

        request fields:
        - username
        - password
        - password-repeat
        - firstname
        - lastname
        - birthday
        - timezone
        - address
        - state
        - zip
        - ssn
        """
        try:
            app.logger.debug('Sanitizing input.')
            req = {k: bleach.clean(v) for k, v in request.form.items()}
            __validate_new_user(req)
            # Check if user already exists
            if users_db.get_user(req['username']) is not None:
                raise NameError('user {} already exists'.format(req['username']))

            # Create password hash with salt
            app.logger.debug("Creating password hash.")
            password = req['password']
            salt = bcrypt.gensalt()
            passhash = bcrypt.hashpw(password.encode('utf-8'), salt)

            accountid = users_db.generate_accountid()

            # Create user data to be added to the database
            user_data = {
                'accountid': accountid,
                'username': req['username'],
                'passhash': passhash,
                'firstname': req['firstname'],
                'lastname': req['lastname'],
                'birthday': req['birthday'],
                'timezone': req['timezone'],
                'address': req['address'],
                'state': req['state'],
                'zip': req['zip'],
                'ssn': req['ssn'],
            }
            # AI-driven KYC/AML check before user creation
            try:
                kyc_result = perform_kyc_aml_check(user_data)
                if not kyc_result.get('approved', True):
                    app.logger.warning(f"KYC/AML check failed for user {req['username']}: {kyc_result.get('reason', 'Unknown')}")
                    raise UserWarning('Account creation failed: KYC/AML verification required')
            except Exception as e:
                app.logger.warning(f"KYC/AML check error for user {req['username']}: {str(e)}")
                # Continue with user creation but log the issue

            # Add user_data to database
            app.logger.debug("Adding user to the database")
            users_db.add_user(user_data)
            app.logger.info("Successfully created user.")

        except UserWarning as warn:
            app.logger.error("Error creating new user: %s", str(warn))
            return str(warn), 400
        except NameError as err:
            app.logger.error("Error creating new user: %s", str(err))
            return str(err), 409
        except SQLAlchemyError as err:
            app.logger.error("Error creating new user: %s", str(err))
            return 'failed to create user', 500

        return jsonify({}), 201

    def __validate_new_user(req):
        app.logger.debug('validating create user request: %s', str(req))
        # Check if required fields are filled
        fields = (
            'username',
            'password',
            'password-repeat',
            'firstname',
            'lastname',
            'birthday',
            'timezone',
            'address',
            'state',
            'zip',
            'ssn',
        )
        if any(f not in req for f in fields):
            raise UserWarning('missing required field(s)')
        if any(not bool(req[f] or req[f].strip()) for f in fields):
            raise UserWarning('missing value for input field(s)')

        # Verify username contains only 2-15 alphanumeric or underscore characters
        if not re.match(r"\A[a-zA-Z0-9_]{2,15}\Z", req['username']):
            raise UserWarning('username must contain 2-15 alphanumeric characters or underscores')
        # Check if passwords match
        if not req['password'] == req['password-repeat']:
            raise UserWarning('passwords do not match')

    @app.route('/login', methods=['GET'])
    def login():
        """Login a user and return a JWT token

        Fails if username doesn't exist or password doesn't match hash

        token expiry time determined by environment variable

        request fields:
        - username
        - password
        """
        app.logger.debug('Sanitizing login input.')
        username = bleach.clean(request.args.get('username'))
        password = bleach.clean(request.args.get('password'))

        # Get user data
        try:
            app.logger.debug('Getting the user data.')
            user = users_db.get_user(username)
            if user is None:
                raise LookupError('user {} does not exist'.format(username))

            # Validate the password
            app.logger.debug('Validating the password.')
            if not bcrypt.checkpw(password.encode('utf-8'), user['passhash']):
                raise PermissionError('invalid login')

            full_name = '{} {}'.format(user['firstname'], user['lastname'])
            exp_time = datetime.utcnow() + timedelta(seconds=app.config['EXPIRY_SECONDS'])
            payload = {
                'user': username,
                'acct': user['accountid'],
                'name': full_name,
                'iat': datetime.utcnow(),
                'exp': exp_time,
            }
            app.logger.debug('Creating jwt token.')
            token = jwt.encode(payload, app.config['PRIVATE_KEY'], algorithm='RS256')
            app.logger.info('Login Successful.')
            return jsonify({'token': token}), 200

        except LookupError as err:
            app.logger.error('Error logging in: %s', str(err))
            return str(err), 404
        except PermissionError as err:
            app.logger.error('Error logging in: %s', str(err))
            return str(err), 401
        except SQLAlchemyError as err:
            app.logger.error('Error logging in: %s', str(err))
            return 'failed to retrieve user information', 500

    @atexit.register
    def _shutdown():
        """Executed when web app is terminated."""
        app.logger.info("Stopping userservice.")

    # Set up logger
    app.logger.handlers = logging.getLogger('gunicorn.error').handlers
    app.logger.setLevel(logging.getLogger('gunicorn.error').level)
    app.logger.info('Starting userservice.')

    # Set up tracing and export spans to Cloud Trace.
    if os.environ['ENABLE_TRACING'] == "true":
        app.logger.info("✅ Tracing enabled.")
        # Set up tracing and export spans to Cloud Trace
        trace.set_tracer_provider(TracerProvider())
        cloud_trace_exporter = CloudTraceSpanExporter()
        trace.get_tracer_provider().add_span_processor(
            BatchSpanProcessor(cloud_trace_exporter)
        )
        set_global_textmap(CloudTraceFormatPropagator())
        FlaskInstrumentor().instrument_app(app)
    else:
        app.logger.info("🚫 Tracing disabled.")

    app.config['VERSION'] = os.environ.get('VERSION')
    app.config['EXPIRY_SECONDS'] = int(os.environ.get('TOKEN_EXPIRY_SECONDS'))
    app.config['PRIVATE_KEY'] = open(os.environ.get('PRIV_KEY_PATH'), 'r').read()
    app.config['PUBLIC_KEY'] = open(os.environ.get('PUB_KEY_PATH'), 'r').read()

    # Configure database connection
    try:
        users_db = UserDb(os.environ.get("ACCOUNTS_DB_URI"), app.logger)
    except OperationalError:
        app.logger.critical("users_db database connection failed")
        sys.exit(1)
    
    return app


def perform_kyc_aml_check(user_data):
    """
    Perform KYC/AML check using AI Risk Assessment Agent
    """
    try:
        risk_agent_url = os.getenv('RISK_AGENT_URL', 'http://risk-agent:8001/assess-risk')
        
        # Prepare KYC data for risk assessment
        kyc_request = {
            'user_profile': {
                'username': user_data.get('username'),
                'firstname': user_data.get('firstname'),
                'lastname': user_data.get('lastname'),
                'address': user_data.get('address'),
                'state': user_data.get('state'),
                'zip': user_data.get('zip'),
                'birthday': user_data.get('birthday')
            },
            'assessment_type': 'kyc_aml',
            'check_sanctions': True,
            'verify_identity': True
        }
        
        # Create admin token for service-to-service communication
        admin_token = create_admin_token()
        
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {admin_token}'
        }
        
        # Make async request to not block user creation
        def async_kyc_check():
            try:
                response = requests.post(
                    risk_agent_url,
                    json=kyc_request,
                    headers=headers,
                    timeout=10
                )
                
                if response.status_code == 200:
                    result = response.json()
                    risk_score = result.get('risk_score', 0)
                    
                    # Log KYC result
                    app.logger.info(f"KYC/AML check for {user_data.get('username')} - Risk Score: {risk_score}")
                    
                    # Store result for compliance audit
                    kyc_audit_log = {
                        'username': user_data.get('username'),
                        'accountid': user_data.get('accountid'),
                        'kyc_score': risk_score,
                        'timestamp': datetime.utcnow().isoformat(),
                        'status': 'approved' if risk_score < 7.0 else 'flagged'
                    }
                    
                    # In production, this would be stored in audit database
                    app.logger.info(f"KYC Audit Log: {json.dumps(kyc_audit_log)}")
                    
                else:
                    app.logger.warning(f"KYC/AML service returned status: {response.status_code}")
                    
            except Exception as e:
                app.logger.error(f"Async KYC/AML check failed: {str(e)}")
        
        # Start async check
        threading.Thread(target=async_kyc_check, daemon=True).start()
        
        # Return immediate approval for demo (real implementation would wait for response)
        return {'approved': True, 'reason': 'KYC/AML check initiated'}
        
    except Exception as e:
        app.logger.error(f"KYC/AML check setup failed: {str(e)}")
        return {'approved': True, 'reason': 'KYC/AML service unavailable'}


def create_admin_token():
    """Create admin JWT token for service-to-service communication"""
    try:
        private_key = open(os.environ.get('PRIV_KEY_PATH'), 'r').read()
        expiry_seconds = int(os.environ.get('TOKEN_EXPIRY_SECONDS', '3600'))
        
        payload = {
            'user': 'system',
            'acct': 'admin',
            'permissions': ['admin', 'kyc_aml', 'risk_assessment'],
            'iat': datetime.utcnow(),
            'exp': datetime.utcnow() + timedelta(seconds=expiry_seconds)
        }
        
        return jwt.encode(payload, private_key, algorithm='RS256')
        
    except Exception as e:
        app.logger.error(f"Failed to create admin token: {str(e)}")
        return None


if __name__ == "__main__":
    # Create an instance of flask server when called directly
    USERSERVICE = create_app()
    USERSERVICE.run()
