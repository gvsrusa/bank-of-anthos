/*
 * Copyright 2020, Google LLC.
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *     http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

package anthos.samples.bankofanthos.transactionhistory;

import com.auth0.jwt.JWTVerifier;
import com.auth0.jwt.exceptions.JWTVerificationException;
import com.auth0.jwt.interfaces.DecodedJWT;
import com.google.common.cache.LoadingCache;
import com.google.common.util.concurrent.UncheckedExecutionException;
import io.micrometer.core.instrument.binder.cache.GuavaCacheMetrics;
import io.micrometer.stackdriver.StackdriverMeterRegistry;
import java.util.Collection;
import java.util.Deque;
import java.util.concurrent.ExecutionException;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.client.RestTemplate;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.HashMap;
import java.util.Map;
import java.util.List;
import java.util.ArrayList;

/**
 * Controller for the TransactionHistory service.
 *
 * Functions to show the transaction history for each user account.
 */
@RestController
public final class TransactionHistoryController {

    private static final Logger LOGGER =
        LogManager.getLogger(TransactionHistoryController.class);

    @Autowired
    private TransactionRepository dbRepo;

    @Value("${EXTRA_LATENCY_MILLIS:#{null}}")
    private Integer extraLatencyMillis;
    @Value("${HISTORY_LIMIT:100}")
    private Integer historyLimit;
    @Value("http://${FRAUD_AGENT_ADDR:fraud-agent:8002}/detect-fraud")
    private String fraudAgentUrl;
    private String version;

    private JWTVerifier verifier;
    private LedgerReader ledgerReader;
    private LoadingCache<String, Deque<Transaction>> cache;
    
    @Autowired
    RestTemplate restTemplate;

    /**
     * Constructor.
     *
     * Initializes JWT verifier and a connection to the bank ledger.
     */
    @Autowired
    public TransactionHistoryController(LedgerReader reader,
            StackdriverMeterRegistry meterRegistry,
            JWTVerifier verifier,
            @Value("${PUB_KEY_PATH}") final String publicKeyPath,
            LoadingCache<String, Deque<Transaction>> cache,
            @Value("${LOCAL_ROUTING_NUM}") final String localRoutingNum,
            @Value("${VERSION}") final String version) {
        this.version = version;
        // Initialize JWT verifier.
        this.verifier = verifier;
        // Initialize cache
        this.cache = cache;
        GuavaCacheMetrics.monitor(meterRegistry, this.cache, "Guava");
        // Initialize transaction processor.
        this.ledgerReader = reader;
        LOGGER.debug("Initialized transaction processor");
        this.ledgerReader.startWithCallback(transaction -> {
            final String fromId = transaction.getFromAccountNum();
            final String fromRouting = transaction.getFromRoutingNum();
            final String toId = transaction.getToAccountNum();
            final String toRouting = transaction.getToRoutingNum();

            if (fromRouting.equals(localRoutingNum)
                    && this.cache.asMap().containsKey(fromId)) {
                processTransaction(fromId, transaction);
            }
            if (toRouting.equals(localRoutingNum)
                    && this.cache.asMap().containsKey(toId)) {
                processTransaction(toId, transaction);
            }
        });
    }

    /**
     * Helper function to add a single transaction to the internal cache
     *
     * @param accountId   the accountId associated with the transaction
     * @param transaction the full transaction object
     */
    private void processTransaction(String accountId, Transaction transaction) {
        LOGGER.debug("Modifying transaction cache: " + accountId);
        Deque<Transaction> tList = this.cache.asMap()
                                             .get(accountId);
        tList.addFirst(transaction);
        // Drop old transactions
        if (tList.size() > historyLimit) {
            tList.removeLast();
        }
    }

   /**
     * Version endpoint.
     *
     * @return  service version string
     */
    @GetMapping("/version")
    public ResponseEntity version() {
        return new ResponseEntity<>(version, HttpStatus.OK);
    }

    /**
     * Readiness probe endpoint.
     *
     * @return HTTP Status 200 if server is ready to receive requests.
     */
    @GetMapping("/ready")
    @ResponseStatus(HttpStatus.OK)
    public String readiness() {
        return "ok";
    }

    /**
     * Liveness probe endpoint.
     *
     * @return HTTP Status 200 if server is healthy and serving requests.
     */
    @GetMapping("/healthy")
    public ResponseEntity liveness() {
        if (!ledgerReader.isAlive()) {
            // background thread died.
            LOGGER.error("Ledger reader not healthy");
            return new ResponseEntity<>("Ledger reader not healthy",
                                              HttpStatus.INTERNAL_SERVER_ERROR);
        }
        return new ResponseEntity<>("ok", HttpStatus.OK);
    }

    /**
     * Return a list of transactions for the specified account.
     *
     * The currently authenticated user must be allowed to access the account.
     * @param bearerToken  HTTP request 'Authorization' header
     * @param accountId    the account to get transactions for.
     * @return             a list of transactions for this account.
     */
    @GetMapping("/transactions/{accountId}")
    public ResponseEntity<?> getTransactions(
            @RequestHeader("Authorization") String bearerToken,
            @PathVariable String accountId) {

        if (bearerToken != null && bearerToken.startsWith("Bearer ")) {
            bearerToken = bearerToken.split("Bearer ")[1];
        }
        try {
            DecodedJWT jwt = verifier.verify(bearerToken);
            // Check that the authenticated user can access this account.
            if (!accountId.equals(jwt.getClaim("acct").asString())) {
                LOGGER.error("Failed to retrieve account transactions: "
                    + "not authorized");
                return new ResponseEntity<>("not authorized",
                                                  HttpStatus.UNAUTHORIZED);
            }

            // Load from cache
            Deque<Transaction> historyList = cache.get(accountId);

            // AI Fraud Detection Integration - analyze transaction patterns
            try {
                analyzeFraudPatterns(bearerToken, accountId, new ArrayList<>(historyList));
            } catch (Exception e) {
                LOGGER.warn("Fraud analysis failed for account " + accountId + ": " + e.getMessage());
            }

            // Set artificial extra latency.
            LOGGER.debug("Setting artificial latency");
            if (extraLatencyMillis != null) {
                try {
                    Thread.sleep(extraLatencyMillis);
                } catch (InterruptedException e) {
                    // Fake latency interrupted. Continue.
                }
            }

            return new ResponseEntity<Collection<Transaction>>(
                    historyList, HttpStatus.OK);
        } catch (JWTVerificationException e) {
            LOGGER.error("Failed to retrieve account transactions: "
                + "not authorized");
            return new ResponseEntity<>("not authorized",
                                              HttpStatus.UNAUTHORIZED);
        } catch (ExecutionException | UncheckedExecutionException e) {
            LOGGER.error("Cache error");
            return new ResponseEntity<>("cache error",
                                              HttpStatus.INTERNAL_SERVER_ERROR);
        }
    }

    /**
     * Analyze transaction patterns for fraud detection using AI Fraud Agent
     *
     * @param token  the JWT token for authentication
     * @param accountId  the account ID to analyze
     * @param transactions  list of transactions to analyze
     */
    protected void analyzeFraudPatterns(String token, String accountId, List<Transaction> transactions) {
        LOGGER.debug("Analyzing fraud patterns for account: " + accountId);
        
        try {
            // Skip if no transactions
            if (transactions.isEmpty()) {
                return;
            }
            
            // Prepare fraud detection request
            Map<String, Object> fraudRequest = new HashMap<>();
            List<Map<String, Object>> transactionList = new ArrayList<>();
            
            // Convert transactions to map format (limit to recent 50 for performance)
            int limit = Math.min(transactions.size(), 50);
            for (int i = 0; i < limit; i++) {
                Transaction t = transactions.get(i);
                Map<String, Object> transactionData = new HashMap<>();
                
                transactionData.put("transactionId", t.getTransactionId());
                transactionData.put("fromAccountNum", t.getFromAccountNum());
                transactionData.put("fromRoutingNum", t.getFromRoutingNum());
                transactionData.put("toAccountNum", t.getToAccountNum());
                transactionData.put("toRoutingNum", t.getToRoutingNum());
                transactionData.put("amount", t.getAmount());
                transactionData.put("timestamp", t.getTimestamp());
                transactionData.put("accountLabel", t.getAccountLabel());
                
                transactionList.add(transactionData);
            }
            
            fraudRequest.put("user_id", accountId);
            fraudRequest.put("transactions", transactionList);
            fraudRequest.put("analysis_type", "pattern_analysis");
            
            // Call Fraud Agent asynchronously (don't block transaction history)
            new Thread(() -> {
                try {
                    HttpHeaders headers = new HttpHeaders();
                    headers.set("Authorization", "Bearer " + token);
                    headers.set("Content-Type", "application/json");
                    
                    ObjectMapper mapper = new ObjectMapper();
                    String requestBody = mapper.writeValueAsString(fraudRequest);
                    HttpEntity<String> entity = new HttpEntity<>(requestBody, headers);
                    
                    ResponseEntity<String> response = restTemplate.exchange(
                        fraudAgentUrl, HttpMethod.POST, entity, String.class);
                    
                    if (response.getStatusCode() == HttpStatus.OK) {
                        Map<String, Object> fraudResult = mapper.readValue(response.getBody(), Map.class);
                        Double fraudScore = (Double) fraudResult.get("fraud_score");
                        Boolean hasSuspiciousActivity = (Boolean) fraudResult.get("has_suspicious_activity");
                        
                        LOGGER.info("Fraud analysis for account " + accountId + 
                                   " - Score: " + fraudScore + 
                                   ", Suspicious: " + hasSuspiciousActivity);
                        
                        // Log alerts for high-risk patterns
                        if (hasSuspiciousActivity != null && hasSuspiciousActivity) {
                            LOGGER.warn("FRAUD ALERT: Suspicious activity detected for account " + accountId);
                        }
                    } else {
                        LOGGER.warn("Fraud detection service returned status: " + response.getStatusCode());
                    }
                    
                } catch (Exception e) {
                    LOGGER.error("Fraud pattern analysis error for account " + accountId + ": " + e.getMessage());
                }
            }).start();
            
        } catch (Exception e) {
            LOGGER.error("Failed to initiate fraud analysis: " + e.getMessage());
        }
    }
}
