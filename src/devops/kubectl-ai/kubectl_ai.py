#!/usr/bin/env python3
"""
kubectl-ai: AI-powered Kubernetes cluster management for IntelliBank
Integrates with Gemini AI for intelligent cluster operations and troubleshooting
"""

import asyncio
import json
import logging
import os
import sys
from datetime import datetime
from typing import Dict, List, Any, Optional

import click
import yaml
import google.generativeai as genai
from kubernetes import client, config
from kubernetes.client.rest import ApiException
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.syntax import Syntax
import httpx
import structlog

from .ai_advisor import KubernetesAIAdvisor
from .cluster_analyzer import ClusterAnalyzer
from .resource_optimizer import ResourceOptimizer


structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.dev.ConsoleRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)
console = Console()


class KubectlAI:
    """Main kubectl-ai application class"""
    
    def __init__(self):
        self.config = self._load_config()
        self.k8s_client = None
        self.ai_advisor = None
        self.cluster_analyzer = None
        self.resource_optimizer = None
        
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from environment"""
        return {
            "gemini_api_key": os.getenv("GEMINI_API_KEY", ""),
            "model_name": os.getenv("GEMINI_MODEL", "gemini-1.5-pro"),
            "temperature": float(os.getenv("GEMINI_TEMPERATURE", "0.1")),
            "namespace": os.getenv("KUBERNETES_NAMESPACE", "intellibank"),
            "context_name": os.getenv("KUBECTL_CONTEXT", ""),
            "enable_dangerous_operations": os.getenv("ENABLE_DANGEROUS_OPS", "false").lower() == "true",
            "log_level": os.getenv("LOG_LEVEL", "INFO")
        }
    
    async def initialize(self):
        """Initialize kubectl-ai components"""
        try:
            # Configure Gemini AI
            if not self.config["gemini_api_key"]:
                raise ValueError("GEMINI_API_KEY environment variable required")
            
            genai.configure(api_key=self.config["gemini_api_key"])
            
            # Initialize Kubernetes client
            try:
                config.load_incluster_config()
            except:
                config.load_kube_config(context=self.config["context_name"] or None)
            
            self.k8s_client = client.ApiClient()
            
            # Initialize AI components
            self.ai_advisor = KubernetesAIAdvisor(self.config)
            self.cluster_analyzer = ClusterAnalyzer(self.config, self.k8s_client)
            self.resource_optimizer = ResourceOptimizer(self.config, self.k8s_client)
            
            await self.ai_advisor.initialize()
            await self.cluster_analyzer.initialize()
            await self.resource_optimizer.initialize()
            
            logger.info("kubectl-ai initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize kubectl-ai: {e}")
            raise
    
    async def analyze_cluster(self, deep_analysis: bool = False) -> Dict[str, Any]:
        """Analyze cluster health and performance"""
        console.print(Panel("🔍 Analyzing IntelliBank Cluster", style="blue"))
        
        analysis = await self.cluster_analyzer.analyze_cluster(deep_analysis)
        
        # Display results
        self._display_cluster_analysis(analysis)
        
        return analysis
    
    async def diagnose_issue(self, issue_description: str) -> Dict[str, Any]:
        """Diagnose cluster issues using AI"""
        console.print(Panel(f"🩺 Diagnosing: {issue_description}", style="yellow"))
        
        # Get current cluster state
        cluster_state = await self.cluster_analyzer.get_cluster_state()
        
        # Use AI to diagnose
        diagnosis = await self.ai_advisor.diagnose_issue(issue_description, cluster_state)
        
        # Display diagnosis
        self._display_diagnosis(diagnosis)
        
        return diagnosis
    
    async def optimize_resources(self, target_component: Optional[str] = None) -> Dict[str, Any]:
        """Optimize cluster resources using AI recommendations"""
        console.print(Panel("⚡ Optimizing Cluster Resources", style="green"))
        
        optimization = await self.resource_optimizer.optimize_resources(target_component)
        
        # Display optimization results
        self._display_optimization(optimization)
        
        return optimization
    
    async def monitor_ai_agents(self) -> Dict[str, Any]:
        """Monitor IntelliBank AI agents specifically"""
        console.print(Panel("🤖 Monitoring IntelliBank AI Agents", style="magenta"))
        
        agent_status = await self.cluster_analyzer.analyze_ai_agents()
        
        # Display AI agent status
        self._display_ai_agent_status(agent_status)
        
        return agent_status
    
    async def troubleshoot_ai_service(self, service_name: str) -> Dict[str, Any]:
        """Troubleshoot specific AI service issues"""
        console.print(Panel(f"🔧 Troubleshooting AI Service: {service_name}", style="red"))
        
        troubleshooting = await self.ai_advisor.troubleshoot_ai_service(service_name)
        
        # Display troubleshooting steps
        self._display_troubleshooting(troubleshooting)
        
        return troubleshooting
    
    def _display_cluster_analysis(self, analysis: Dict[str, Any]):
        """Display cluster analysis results"""
        # Cluster health overview
        health = analysis.get("health_overview", {})
        
        health_table = Table(title="Cluster Health Overview")
        health_table.add_column("Component", style="cyan")
        health_table.add_column("Status", style="green")
        health_table.add_column("Details")
        
        for component, status in health.items():
            status_style = "green" if status.get("healthy", False) else "red"
            health_table.add_row(
                component,
                f"[{status_style}]{status.get('status', 'Unknown')}[/{status_style}]",
                status.get("details", "")
            )
        
        console.print(health_table)
        
        # AI-specific insights
        ai_insights = analysis.get("ai_insights", [])
        if ai_insights:
            console.print("\n🧠 AI-Generated Insights:")
            for insight in ai_insights:
                console.print(f"• {insight}")
    
    def _display_diagnosis(self, diagnosis: Dict[str, Any]):
        """Display diagnosis results"""
        console.print("\n🔍 Diagnosis Results:")
        
        # Root cause analysis
        root_causes = diagnosis.get("root_causes", [])
        if root_causes:
            console.print("\n🎯 Likely Root Causes:")
            for i, cause in enumerate(root_causes, 1):
                console.print(f"{i}. {cause}")
        
        # Recommended actions
        recommendations = diagnosis.get("recommendations", [])
        if recommendations:
            console.print("\n💡 Recommended Actions:")
            for i, rec in enumerate(recommendations, 1):
                console.print(f"{i}. {rec}")
        
        # Generated commands
        commands = diagnosis.get("suggested_commands", [])
        if commands:
            console.print("\n⚙️  Suggested Commands:")
            for cmd in commands:
                console.print(Syntax(cmd, "bash", theme="monokai"))
    
    def _display_optimization(self, optimization: Dict[str, Any]):
        """Display resource optimization results"""
        # Optimization summary
        summary = optimization.get("summary", {})
        
        console.print(f"\n📊 Optimization Summary:")
        console.print(f"• Potential CPU savings: {summary.get('cpu_savings', '0%')}")
        console.print(f"• Potential memory savings: {summary.get('memory_savings', '0%')}")
        console.print(f"• Estimated cost reduction: {summary.get('cost_reduction', '$0/month')}")
        
        # Specific recommendations
        recommendations = optimization.get("recommendations", [])
        if recommendations:
            rec_table = Table(title="Resource Optimization Recommendations")
            rec_table.add_column("Component", style="cyan")
            rec_table.add_column("Current", style="yellow")
            rec_table.add_column("Recommended", style="green")
            rec_table.add_column("Impact")
            
            for rec in recommendations:
                rec_table.add_row(
                    rec.get("component", ""),
                    rec.get("current_config", ""),
                    rec.get("recommended_config", ""),
                    rec.get("impact", "")
                )
            
            console.print(rec_table)
    
    def _display_ai_agent_status(self, status: Dict[str, Any]):
        """Display AI agent status"""
        agents = status.get("agents", {})
        
        agent_table = Table(title="IntelliBank AI Agents Status")
        agent_table.add_column("Agent", style="cyan")
        agent_table.add_column("Pods", style="blue")
        agent_table.add_column("Status", style="green")
        agent_table.add_column("CPU", style="yellow")
        agent_table.add_column("Memory", style="magenta")
        agent_table.add_column("Requests/min")
        
        for agent_name, agent_data in agents.items():
            status_style = "green" if agent_data.get("healthy", False) else "red"
            agent_table.add_row(
                agent_name,
                str(agent_data.get("pod_count", 0)),
                f"[{status_style}]{agent_data.get('status', 'Unknown')}[/{status_style}]",
                agent_data.get("cpu_usage", "N/A"),
                agent_data.get("memory_usage", "N/A"),
                str(agent_data.get("requests_per_minute", "N/A"))
            )
        
        console.print(agent_table)
        
        # AI performance insights
        insights = status.get("ai_insights", [])
        if insights:
            console.print("\n🤖 AI Performance Insights:")
            for insight in insights:
                console.print(f"• {insight}")
    
    def _display_troubleshooting(self, troubleshooting: Dict[str, Any]):
        """Display troubleshooting steps"""
        console.print("\n🔧 Troubleshooting Analysis:")
        
        # Issue summary
        summary = troubleshooting.get("issue_summary", "")
        if summary:
            console.print(f"\n📋 Issue Summary:\n{summary}")
        
        # Step-by-step resolution
        steps = troubleshooting.get("resolution_steps", [])
        if steps:
            console.print("\n🛠️  Resolution Steps:")
            for i, step in enumerate(steps, 1):
                console.print(f"{i}. {step}")
        
        # Commands to execute
        commands = troubleshooting.get("commands", [])
        if commands:
            console.print("\n💻 Commands to Execute:")
            for cmd in commands:
                console.print(Syntax(cmd, "bash", theme="monokai"))


@click.group()
@click.option('--namespace', '-n', default='intellibank', help='Kubernetes namespace')
@click.option('--verbose', '-v', is_flag=True, help='Verbose output')
@click.pass_context
async def cli(ctx, namespace, verbose):
    """kubectl-ai: AI-powered Kubernetes management for IntelliBank"""
    ctx.ensure_object(dict)
    ctx.obj['namespace'] = namespace
    ctx.obj['verbose'] = verbose
    
    if verbose:
        logging.basicConfig(level=logging.DEBUG)
    else:
        logging.basicConfig(level=logging.INFO)


@cli.command()
@click.option('--deep', is_flag=True, help='Perform deep cluster analysis')
@click.pass_context
async def analyze(ctx, deep):
    """Analyze IntelliBank cluster health and performance"""
    kubectl_ai = KubectlAI()
    await kubectl_ai.initialize()
    
    await kubectl_ai.analyze_cluster(deep_analysis=deep)


@cli.command()
@click.argument('issue_description')
@click.pass_context
async def diagnose(ctx, issue_description):
    """Diagnose cluster issues using AI"""
    kubectl_ai = KubectlAI()
    await kubectl_ai.initialize()
    
    await kubectl_ai.diagnose_issue(issue_description)


@cli.command()
@click.option('--component', help='Specific component to optimize')
@click.pass_context
async def optimize(ctx, component):
    """Optimize cluster resources using AI recommendations"""
    kubectl_ai = KubectlAI()
    await kubectl_ai.initialize()
    
    await kubectl_ai.optimize_resources(target_component=component)


@cli.command()
@click.pass_context
async def monitor_agents(ctx):
    """Monitor IntelliBank AI agents"""
    kubectl_ai = KubectlAI()
    await kubectl_ai.initialize()
    
    await kubectl_ai.monitor_ai_agents()


@cli.command()
@click.argument('service_name')
@click.pass_context
async def troubleshoot(ctx, service_name):
    """Troubleshoot specific AI service issues"""
    kubectl_ai = KubectlAI()
    await kubectl_ai.initialize()
    
    await kubectl_ai.troubleshoot_ai_service(service_name)


@cli.command()
@click.pass_context
async def agent_status(ctx):
    """Get detailed status of all AI agents"""
    kubectl_ai = KubectlAI()
    await kubectl_ai.initialize()
    
    try:
        # Get status from orchestration service
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "http://orchestration-service:8004/agents/status",
                timeout=10
            )
            
            if response.status_code == 200:
                status_data = response.json()
                
                console.print(Panel("🤖 IntelliBank AI Agents Status", style="blue"))
                
                agents = status_data.get("agents", {})
                for agent_id, agent_info in agents.items():
                    health_style = "green" if agent_info.get("health", {}).get("status") == "healthy" else "red"
                    
                    console.print(f"\n📍 {agent_info.get('agent_name', agent_id)}")
                    console.print(f"   Type: {agent_info.get('agent_type')}")
                    console.print(f"   Status: [{health_style}]{agent_info.get('health', {}).get('status', 'Unknown')}[/{health_style}]")
                    console.print(f"   Endpoint: {agent_info.get('endpoint_url')}")
                    console.print(f"   Capabilities: {', '.join(agent_info.get('capabilities', []))}")
                    console.print(f"   Last Heartbeat: {agent_info.get('last_heartbeat')}")
            else:
                console.print(f"❌ Failed to get agent status: HTTP {response.status_code}")
                
    except Exception as e:
        console.print(f"❌ Error getting agent status: {str(e)}")


@cli.command()
@click.argument('query')
@click.pass_context
async def ask(ctx, query):
    """Ask AI advisor about cluster management"""
    kubectl_ai = KubectlAI()
    await kubectl_ai.initialize()
    
    console.print(Panel(f"💭 AI Query: {query}", style="blue"))
    
    try:
        # Get current cluster state for context
        cluster_state = await kubectl_ai.cluster_analyzer.get_cluster_state()
        
        # Ask AI advisor
        response = await kubectl_ai.ai_advisor.answer_question(query, cluster_state)
        
        console.print("\n🧠 AI Response:")
        console.print(response.get("answer", "No response generated"))
        
        # Show suggested commands if any
        commands = response.get("suggested_commands", [])
        if commands:
            console.print("\n💻 Suggested Commands:")
            for cmd in commands:
                console.print(Syntax(cmd, "bash", theme="monokai"))
                
    except Exception as e:
        console.print(f"❌ AI query failed: {str(e)}")


@cli.command()
@click.pass_context
async def health_check(ctx):
    """Comprehensive health check of IntelliBank platform"""
    kubectl_ai = KubectlAI()
    await kubectl_ai.initialize()
    
    console.print(Panel("🏥 IntelliBank Platform Health Check", style="green"))
    
    try:
        # Check core banking services
        banking_services = [
            "frontend", "userservice", "balances-api", 
            "transactionhistory", "ledgerwriter", "contacts"
        ]
        
        # Check AI services
        ai_services = [
            "risk-agent", "fraud-agent", "advisory-agent", 
            "orchestration-service", "mcp-server"
        ]
        
        # Banking services status
        banking_table = Table(title="Core Banking Services")
        banking_table.add_column("Service", style="cyan")
        banking_table.add_column("Status", style="green")
        banking_table.add_column("Pods Ready")
        banking_table.add_column("Last Restart")
        
        v1 = client.CoreV1Api(kubectl_ai.k8s_client)
        apps_v1 = client.AppsV1Api(kubectl_ai.k8s_client)
        
        for service in banking_services:
            try:
                deployment = apps_v1.read_namespaced_deployment(
                    name=service, 
                    namespace=ctx.obj['namespace']
                )
                
                ready_replicas = deployment.status.ready_replicas or 0
                total_replicas = deployment.spec.replicas or 0
                
                status = "Healthy" if ready_replicas == total_replicas else "Degraded"
                status_style = "green" if ready_replicas == total_replicas else "red"
                
                banking_table.add_row(
                    service,
                    f"[{status_style}]{status}[/{status_style}]",
                    f"{ready_replicas}/{total_replicas}",
                    "N/A"  # Would need pod details for restart times
                )
                
            except ApiException:
                banking_table.add_row(
                    service,
                    "[red]Not Found[/red]",
                    "0/0",
                    "N/A"
                )
        
        console.print(banking_table)
        
        # AI services status
        ai_table = Table(title="AI Services")
        ai_table.add_column("AI Service", style="magenta")
        ai_table.add_column("Status", style="green")
        ai_table.add_column("Pods Ready")
        ai_table.add_column("Health Endpoint")
        
        for service in ai_services:
            try:
                deployment = apps_v1.read_namespaced_deployment(
                    name=service,
                    namespace=ctx.obj['namespace']
                )
                
                ready_replicas = deployment.status.ready_replicas or 0
                total_replicas = deployment.spec.replicas or 0
                
                status = "Healthy" if ready_replicas == total_replicas else "Degraded"
                status_style = "green" if ready_replicas == total_replicas else "red"
                
                # Check health endpoint
                health_status = "❓"
                try:
                    async with httpx.AsyncClient() as client:
                        health_response = await client.get(f"http://{service}:8001/health", timeout=5)
                        health_status = "✅" if health_response.status_code == 200 else "❌"
                except:
                    health_status = "❌"
                
                ai_table.add_row(
                    service,
                    f"[{status_style}]{status}[/{status_style}]",
                    f"{ready_replicas}/{total_replicas}",
                    health_status
                )
                
            except ApiException:
                ai_table.add_row(
                    service,
                    "[red]Not Found[/red]",
                    "0/0",
                    "❌"
                )
        
        console.print(ai_table)
        
    except Exception as e:
        console.print(f"❌ Health check failed: {str(e)}")


@cli.command()
@click.pass_context
async def interactive(ctx):
    """Start interactive AI-powered kubectl session"""
    kubectl_ai = KubectlAI()
    await kubectl_ai.initialize()
    
    console.print(Panel("🚀 kubectl-ai Interactive Mode", style="bold blue"))
    console.print("Type 'help' for available commands, 'exit' to quit\n")
    
    while True:
        try:
            query = console.input("\n[bold cyan]kubectl-ai>[/bold cyan] ")
            
            if query.lower() in ['exit', 'quit']:
                break
            elif query.lower() == 'help':
                console.print("""
Available commands:
• analyze - Analyze cluster health
• diagnose <issue> - Diagnose cluster issues  
• optimize - Optimize resources
• monitor - Monitor AI agents
• troubleshoot <service> - Troubleshoot AI service
• status - Get agent status
• ask <question> - Ask AI about cluster
• exit - Exit interactive mode
""")
                continue
            elif query.lower() == 'analyze':
                await kubectl_ai.analyze_cluster()
            elif query.lower().startswith('diagnose '):
                issue = query[9:]
                await kubectl_ai.diagnose_issue(issue)
            elif query.lower() == 'optimize':
                await kubectl_ai.optimize_resources()
            elif query.lower() == 'monitor':
                await kubectl_ai.monitor_ai_agents()
            elif query.lower().startswith('troubleshoot '):
                service = query[13:]
                await kubectl_ai.troubleshoot_ai_service(service)
            elif query.lower() == 'status':
                await kubectl_ai.monitor_ai_agents()
            elif query.lower().startswith('ask '):
                question = query[4:]
                await kubectl_ai.ai_advisor.answer_question(question)
            else:
                console.print("❓ Unknown command. Type 'help' for available commands.")
                
        except KeyboardInterrupt:
            break
        except Exception as e:
            console.print(f"❌ Error: {str(e)}")
    
    console.print("\n👋 Goodbye!")


def main():
    """Main entry point"""
    # Convert sync click commands to async
    import asyncio
    
    def async_command(f):
        def wrapper(*args, **kwargs):
            return asyncio.run(f(*args, **kwargs))
        return wrapper
    
    # Apply async wrapper to commands
    cli.commands['analyze'].callback = async_command(cli.commands['analyze'].callback)
    cli.commands['diagnose'].callback = async_command(cli.commands['diagnose'].callback)
    cli.commands['optimize'].callback = async_command(cli.commands['optimize'].callback)
    cli.commands['monitor-agents'].callback = async_command(cli.commands['monitor-agents'].callback)
    cli.commands['troubleshoot'].callback = async_command(cli.commands['troubleshoot'].callback)
    cli.commands['agent-status'].callback = async_command(cli.commands['agent-status'].callback)
    cli.commands['ask'].callback = async_command(cli.commands['ask'].callback)
    cli.commands['health-check'].callback = async_command(cli.commands['health-check'].callback)
    cli.commands['interactive'].callback = async_command(cli.commands['interactive'].callback)
    
    cli()


if __name__ == '__main__':
    main()