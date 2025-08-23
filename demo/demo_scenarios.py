#!/usr/bin/env python3
"""
Demo Scenarios for IntelliBank AI-powered Banking Platform
Interactive demonstrations showcasing AI agents and banking features
"""

import asyncio
import json
import time
import random
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import httpx
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Confirm, Prompt
import argparse

console = Console()


@dataclass
class DemoCustomer:
    """Demo customer profile"""
    customer_id: str
    name: str
    account_balance: float
    risk_profile: str
    account_age_days: int
    avg_transaction_amount: float


@dataclass
class DemoTransaction:
    """Demo transaction"""
    transaction_id: str
    customer_id: str
    amount: float
    merchant: str
    location: str
    is_suspicious: bool = False


class IntelliDemoRunner:
    """Interactive demo runner for IntelliBank platform"""
    
    def __init__(self, base_url: str = "http://localhost:8080"):
        self.base_url = base_url
        self.ai_agent_urls = {
            "risk": "http://localhost:8001",
            "fraud": "http://localhost:8002", 
            "advisory": "http://localhost:8003",
            "orchestration": "http://localhost:8004"
        }
        self.customers = self._create_demo_customers()
        self.demo_transactions = self._create_demo_transactions()
    
    def _create_demo_customers(self) -> List[DemoCustomer]:
        """Create sample customers for demo"""
        return [
            DemoCustomer("CUST-001", "Alice Johnson", 15750.00, "low", 1095, 285.50),
            DemoCustomer("CUST-002", "Bob Smith", 3240.00, "medium", 365, 125.75),
            DemoCustomer("CUST-003", "Carol Davis", 45000.00, "low", 2190, 850.00),
            DemoCustomer("CUST-004", "David Wilson", 875.00, "high", 45, 95.25),
        ]
    
    def _create_demo_transactions(self) -> List[DemoTransaction]:
        """Create sample transactions for demo"""
        return [
            # Normal transactions
            DemoTransaction("TXN-001", "CUST-001", 89.50, "Whole Foods", "San Francisco, CA"),
            DemoTransaction("TXN-002", "CUST-001", 45.00, "Shell Gas Station", "San Francisco, CA"),
            DemoTransaction("TXN-003", "CUST-002", 1250.00, "Apple Store", "Palo Alto, CA"),
            DemoTransaction("TXN-004", "CUST-003", 25.50, "Starbucks", "San Francisco, CA"),
            
            # Suspicious transactions
            DemoTransaction("TXN-005", "CUST-002", 5000.00, "Unknown Merchant", "Lagos, Nigeria", True),
            DemoTransaction("TXN-006", "CUST-004", 850.00, "Bitcoin ATM", "Las Vegas, NV", True),
            DemoTransaction("TXN-007", "CUST-001", 15000.00, "Wire Transfer", "Moscow, Russia", True),
        ]
    
    async def show_welcome_screen(self):
        """Display welcome screen and demo menu"""
        console.clear()
        
        welcome_panel = Panel.fit(
            "[bold blue]🏦 IntelliBank AI-Powered Banking Platform[/bold blue]\n"
            "[green]✨ Hackathon Demo - GKE Turns 10[/green]\n\n"
            "[yellow]Autonomous AI agents for financial services:[/yellow]\n"
            "• 🤖 Risk Assessment Agent (Sub-100ms response)\n"
            "• 🔍 Fraud Detection Agent (ML + AI hybrid)\n"
            "• 💡 Financial Advisory Agent (Gemini 2M context)\n"
            "• 🎯 Multi-Agent Orchestration (CrewAI)\n"
            "• 🔗 Model Context Protocol Integration\n\n"
            "[dim]Built on GKE Autopilot with Istio Ambient Mode[/dim]",
            border_style="blue"
        )
        
        console.print(welcome_panel)
        console.print()
    
    def show_demo_menu(self) -> str:
        """Show interactive demo menu"""
        console.print("[bold cyan]Available Demo Scenarios:[/bold cyan]\n")
        
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Option", style="cyan", width=8)
        table.add_column("Scenario", style="white", width=40)
        table.add_column("Duration", style="green", width=10)
        
        scenarios = [
            ("1", "Real-time Risk Assessment Demo", "3-5 min"),
            ("2", "Fraud Detection & ML Analysis", "5-7 min"),
            ("3", "AI Financial Advisory Consultation", "4-6 min"),
            ("4", "Multi-Agent Orchestration Flow", "7-10 min"),
            ("5", "Customer Onboarding with KYC/AML", "5-8 min"),
            ("6", "Suspicious Activity Detection", "6-9 min"),
            ("7", "Complete Transaction Journey", "10-15 min"),
            ("8", "AI Chat Interface Demo", "3-5 min"),
            ("9", "kubectl-ai Cluster Management", "5-7 min"),
            ("0", "Exit Demo", "")
        ]
        
        for option, scenario, duration in scenarios:
            table.add_row(option, scenario, duration)
        
        console.print(table)
        console.print()
        
        choice = Prompt.ask(
            "[bold yellow]Select demo scenario[/bold yellow]",
            choices=["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"],
            default="7"
        )
        
        return choice
    
    async def demo_risk_assessment(self):
        """Demo 1: Real-time risk assessment"""
        console.print("\n[bold blue]🤖 Demo 1: Real-time Risk Assessment[/bold blue]")
        console.print()
        
        # Select customer and transaction
        customer = random.choice(self.customers)
        transaction = random.choice([t for t in self.demo_transactions if t.customer_id == customer.customer_id])
        
        console.print(f"[green]Customer:[/green] {customer.name} ({customer.customer_id})")
        console.print(f"[green]Account Balance:[/green] ${customer.account_balance:,.2f}")
        console.print(f"[green]Risk Profile:[/green] {customer.risk_profile.title()}")
        console.print()
        
        console.print(f"[yellow]Transaction:[/yellow] ${transaction.amount:,.2f} at {transaction.merchant}")
        console.print(f"[yellow]Location:[/yellow] {transaction.location}")
        console.print()
        
        # Simulate risk assessment call
        with console.status("[bold green]Calling Risk Assessment Agent...") as status:
            await asyncio.sleep(2)  # Simulate API call
            
            # Mock risk assessment result
            if transaction.amount > customer.avg_transaction_amount * 3:
                risk_score = random.randint(65, 85)
                recommendation = "review"
                risk_factors = ["amount_anomaly", "unusual_merchant"]
            else:
                risk_score = random.randint(15, 45)
                recommendation = "approve"
                risk_factors = []
            
            confidence = random.uniform(0.82, 0.96)
        
        # Display results
        risk_panel = Panel(
            f"[bold]Risk Score:[/bold] {risk_score}/100\n"
            f"[bold]Category:[/bold] {'High Risk' if risk_score > 70 else 'Medium Risk' if risk_score > 40 else 'Low Risk'}\n"
            f"[bold]Recommendation:[/bold] {recommendation.title()}\n"
            f"[bold]Confidence:[/bold] {confidence:.1%}\n"
            f"[bold]Risk Factors:[/bold] {', '.join(risk_factors) if risk_factors else 'None detected'}\n"
            f"[bold]Processing Time:[/bold] 47ms",
            title="🤖 Risk Assessment Results",
            border_style="green" if risk_score < 50 else "yellow" if risk_score < 80 else "red"
        )
        
        console.print(risk_panel)
        
        if risk_score > 70:
            console.print("\n[red]⚠️  High risk detected! Transaction flagged for manual review.[/red]")
        else:
            console.print("\n[green]✅ Transaction approved by AI risk assessment.[/green]")
        
        console.print("\n[dim]Press Enter to continue...[/dim]")
        input()
    
    async def demo_fraud_detection(self):
        """Demo 2: Fraud detection with ML + AI analysis"""
        console.print("\n[bold blue]🔍 Demo 2: Fraud Detection & ML Analysis[/bold blue]")
        console.print()
        
        # Use suspicious transaction
        suspicious_txn = random.choice([t for t in self.demo_transactions if t.is_suspicious])
        customer = next(c for c in self.customers if c.customer_id == suspicious_txn.customer_id)
        
        console.print(f"[green]Customer:[/green] {customer.name}")
        console.print(f"[red]Suspicious Transaction:[/red] ${suspicious_txn.amount:,.2f}")
        console.print(f"[red]Merchant:[/red] {suspicious_txn.merchant}")
        console.print(f"[red]Location:[/red] {suspicious_txn.location}")
        console.print()
        
        # Show ML analysis
        with console.status("[bold green]Running ML fraud detection model...") as status:
            await asyncio.sleep(1.5)
        
        ml_panel = Panel(
            "[bold]ML Model Results:[/bold]\n"
            "• Model: Random Forest Ensemble v2.1\n"
            "• Fraud Probability: 89.3%\n"
            "• Feature Importance: Location (0.42), Amount (0.31), Time (0.27)\n"
            "• Confidence: 91.2%",
            title="🧠 Machine Learning Analysis",
            border_style="yellow"
        )
        console.print(ml_panel)
        
        # Show AI analysis
        with console.status("[bold green]Running AI behavioral analysis...") as status:
            await asyncio.sleep(2)
        
        ai_panel = Panel(
            "[bold]AI Analysis (Gemini 1.5 Pro):[/bold]\n"
            "• Transaction location inconsistent with customer's usual patterns\n"
            "• Amount significantly exceeds customer's historical spending\n"
            "• Merchant category not found in customer's transaction history\n"
            "• Time of transaction outside customer's typical active hours\n"
            "• Device fingerprint does not match known customer devices",
            title="🤖 AI Behavioral Analysis",
            border_style="red"
        )
        console.print(ai_panel)
        
        # Final decision
        decision_panel = Panel(
            "[bold red]FRAUD DETECTED[/bold red]\n\n"
            "[bold]Final Decision:[/bold] Block Transaction\n"
            "[bold]Confidence:[/bold] 94.7%\n"
            "[bold]Actions Taken:[/bold]\n"
            "• Transaction blocked immediately\n"
            "• Customer notified via SMS/email\n"
            "• Case created for fraud investigation team\n"
            "• Card temporarily frozen for security",
            title="🚨 Fraud Detection Decision",
            border_style="red"
        )
        console.print(decision_panel)
        
        console.print("\n[dim]Press Enter to continue...[/dim]")
        input()
    
    async def demo_financial_advisory(self):
        """Demo 3: AI financial advisory consultation"""
        console.print("\n[bold blue]💡 Demo 3: AI Financial Advisory Consultation[/bold blue]")
        console.print()
        
        customer = self.customers[2]  # Carol Davis - high balance customer
        
        console.print(f"[green]Customer Profile:[/green] {customer.name}")
        console.print(f"[green]Account Balance:[/green] ${customer.account_balance:,.2f}")
        console.print(f"[green]Account Age:[/green] {customer.account_age_days} days")
        console.print()
        
        console.print("[yellow]Customer Request:[/yellow] 'I have $45,000 saved up. What should I do with it?'")
        console.print()
        
        with console.status("[bold green]AI Advisory Agent analyzing financial profile...") as status:
            await asyncio.sleep(3)  # Simulate deep analysis
        
        # Show comprehensive analysis
        analysis_panel = Panel(
            "[bold]Financial Profile Analysis:[/bold]\n\n"
            "[green]Strengths:[/green]\n"
            "• Strong cash position relative to spending patterns\n"
            "• Consistent savings behavior over 6 years\n"
            "• Low debt-to-income ratio\n"
            "• Stable transaction patterns\n\n"
            "[yellow]Opportunities:[/yellow]\n"
            "• Cash earning minimal interest (0.01% savings account)\n"
            "• No investment diversification detected\n"
            "• Emergency fund exceeds recommended 6-month threshold\n"
            "• Tax-advantaged account utilization unknown",
            title="📊 Financial Profile Analysis",
            border_style="blue"
        )
        console.print(analysis_panel)
        
        # Show personalized recommendations
        recommendations_panel = Panel(
            "[bold]Personalized Investment Recommendations:[/bold]\n\n"
            "[green]1. Emergency Fund (Keep): $15,000[/green]\n"
            "   • 6 months of expenses in high-yield savings (4.5% APY)\n\n"
            "[blue]2. Investment Portfolio: $25,000[/blue]\n"
            "   • 70% Stock index funds (S&P 500, Total Market)\n"
            "   • 20% Bond index funds (stability)\n"
            "   • 10% International funds (diversification)\n\n"
            "[purple]3. Tax-Advantaged Accounts: $5,000[/purple]\n"
            "   • Max out Roth IRA contribution ($6,500)\n"
            "   • Remaining in taxable investment account\n\n"
            "[bold]Projected Annual Return:[/bold] 7.2% (Conservative estimate)\n"
            "[bold]Risk Level:[/bold] Moderate (matches your stable profile)",
            title="💎 AI Investment Recommendations",
            border_style="green"
        )
        console.print(recommendations_panel)
        
        # Action plan
        action_panel = Panel(
            "[bold]Next Steps Action Plan:[/bold]\n\n"
            "1. [yellow]This Week:[/yellow] Research high-yield savings accounts\n"
            "2. [yellow]Within 2 weeks:[/yellow] Open investment account with low-fee provider\n"
            "3. [yellow]Month 1:[/yellow] Set up automatic monthly investments ($500)\n"
            "4. [yellow]Quarterly:[/yellow] Rebalance portfolio and review performance\n"
            "5. [yellow]Annual:[/yellow] Increase investment amount with salary growth\n\n"
            "[green]Estimated wealth in 10 years: $89,000 - $125,000[/green]",
            title="📅 Implementation Roadmap",
            border_style="cyan"
        )
        console.print(action_panel)
        
        console.print("\n[dim]Press Enter to continue...[/dim]")
        input()
    
    async def demo_multi_agent_orchestration(self):
        """Demo 4: Multi-agent orchestration with CrewAI"""
        console.print("\n[bold blue]🎯 Demo 4: Multi-Agent Orchestration Flow[/bold blue]")
        console.print()
        
        customer = self.customers[1]  # Bob Smith
        transaction = DemoTransaction("TXN-ORCHESTRATION", "CUST-002", 2500.00, "Electronics Store", "San Jose, CA")
        
        console.print(f"[green]Complex Analysis Request:[/green] Transaction of ${transaction.amount:,.2f}")
        console.print(f"[green]Customer:[/green] {customer.name} (Risk Profile: {customer.risk_profile})")
        console.print()
        
        console.print("[yellow]CrewAI Orchestration initiating multi-agent analysis...[/yellow]")
        console.print()
        
        # Show agent coordination
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            
            # Risk agent
            risk_task = progress.add_task("🤖 Risk Agent analyzing transaction patterns...", total=100)
            await asyncio.sleep(1.5)
            progress.update(risk_task, advance=100)
            
            risk_result = {
                "risk_score": 58,
                "category": "medium",
                "factors": ["amount_higher_than_average", "new_merchant_category"],
                "recommendation": "review"
            }
            
            console.print(f"[green]✅ Risk Agent:[/green] Score {risk_result['risk_score']}/100, {risk_result['recommendation']}")
            
            # Fraud agent  
            fraud_task = progress.add_task("🔍 Fraud Agent running ML analysis...", total=100)
            await asyncio.sleep(2)
            progress.update(fraud_task, advance=100)
            
            fraud_result = {
                "fraud_probability": 0.23,
                "decision": "legitimate",
                "ml_confidence": 0.87,
                "behavioral_flags": []
            }
            
            console.print(f"[green]✅ Fraud Agent:[/green] {fraud_result['fraud_probability']:.1%} fraud probability, {fraud_result['decision']}")
            
            # Advisory agent
            advisory_task = progress.add_task("💡 Advisory Agent providing insights...", total=100)
            await asyncio.sleep(1.8)
            progress.update(advisory_task, advance=100)
            
            advisory_result = {
                "spending_analysis": "Electronics purchase aligns with customer interests",
                "budget_impact": "Within monthly discretionary spending limits",
                "recommendations": ["Consider extended warranty", "Track electronics spending"]
            }
            
            console.print(f"[green]✅ Advisory Agent:[/green] Spending analysis and recommendations provided")
        
        console.print()
        
        # Show orchestration decision
        with console.status("[bold green]CrewAI Orchestrator synthesizing agent responses..."):
            await asyncio.sleep(2)
        
        orchestration_panel = Panel(
            "[bold]Multi-Agent Orchestration Results:[/bold]\n\n"
            "[blue]Agent Consensus Analysis:[/blue]\n"
            "• Risk Agent: Medium risk (58/100) - Review recommended\n"
            "• Fraud Agent: Legitimate (77% confidence)\n"
            "• Advisory Agent: Within budget, good purchase decision\n\n"
            "[green]Final Orchestrated Decision:[/green]\n"
            "✅ APPROVE TRANSACTION\n\n"
            "[bold]Reasoning:[/bold]\n"
            "While risk score is medium due to higher amount, fraud analysis\n"
            "shows legitimate patterns and advisory analysis confirms this fits\n"
            "customer's spending profile and interests.\n\n"
            "[bold]Additional Actions:[/bold]\n"
            "• Send spending insights notification\n"
            "• Update customer electronics category preferences\n"
            "• Suggest budget tracking for this category",
            title="🎯 CrewAI Orchestration Decision",
            border_style="green"
        )
        console.print(orchestration_panel)
        
        console.print("\n[dim]Press Enter to continue...[/dim]")
        input()
    
    async def demo_ai_chat_interface(self):
        """Demo 8: AI chat interface"""
        console.print("\n[bold blue]💬 Demo 8: AI Chat Interface[/bold blue]")
        console.print()
        
        customer = self.customers[0]  # Alice Johnson
        
        console.print(f"[green]Logged in as:[/green] {customer.name}")
        console.print("[yellow]AI Banking Assistant ready to help![/yellow]")
        console.print()
        
        # Simulate conversation
        conversations = [
            ("Hi, can you help me understand my spending this month?", 
             "Hello Alice! I'd be happy to help analyze your spending. This month you've spent $1,247 across 23 transactions. Your top categories are:\n• Groceries: $425 (34%)\n• Dining: $285 (23%)\n• Gas: $180 (14%)\n• Shopping: $357 (29%)\n\nYou're tracking 8% under your usual monthly spending. Would you like me to break down any specific category?"),
            
            ("What about my investment portfolio performance?",
             "Your investment portfolio is performing well! Here's a quick summary:\n• Total Value: $18,450 (+2.3% this month)\n• Asset Allocation: 70% stocks, 25% bonds, 5% cash\n• Top Performer: Technology ETF (+4.1%)\n• Monthly Contribution: $500 (automatic)\n\nBased on market conditions and your risk profile, consider rebalancing if stocks exceed 75% allocation."),
            
            ("Can you help me set up a savings goal?",
             "Absolutely! Based on your spending patterns and income, I can see you have capacity for additional savings. What's your goal?\n\nSuggested goals based on your profile:\n• Emergency Fund: $2,500 (3 more months to reach 6-month target)\n• Vacation Fund: $3,000 for next summer\n• Home Down Payment: $15,000 over 2 years\n\nI can set up automatic transfers and track progress. Which interests you most?")
        ]
        
        for i, (question, response) in enumerate(conversations, 1):
            console.print(f"[bold cyan]You:[/bold cyan] {question}")
            
            with console.status("[dim]AI Assistant thinking...") as status:
                await asyncio.sleep(1.5)
            
            ai_panel = Panel(
                response,
                title="🤖 AI Banking Assistant",
                border_style="blue",
                padding=(1, 2)
            )
            console.print(ai_panel)
            console.print()
            
            if i < len(conversations):
                await asyncio.sleep(2)
        
        console.print("[green]✨ The AI assistant provides contextual, personalized financial guidance using Gemini's 2M token context window to understand your complete financial picture![/green]")
        console.print("\n[dim]Press Enter to continue...[/dim]")
        input()
    
    async def demo_kubectl_ai(self):
        """Demo 9: kubectl-ai cluster management"""
        console.print("\n[bold blue]⚙️ Demo 9: kubectl-ai Cluster Management[/bold blue]")
        console.print()
        
        console.print("[yellow]Demonstrating AI-powered Kubernetes cluster management...[/yellow]")
        console.print()
        
        # Simulate kubectl-ai commands
        commands = [
            ("kubectl-ai analyze", "Running AI-powered cluster health analysis..."),
            ("kubectl-ai diagnose risk-agent", "Analyzing risk-agent performance and issues..."),
            ("kubectl-ai optimize resources", "Generating resource optimization recommendations...")
        ]
        
        for command, description in commands:
            console.print(f"[green]$ {command}[/green]")
            
            with console.status(f"[bold green]{description}") as status:
                await asyncio.sleep(2)
            
            if "analyze" in command:
                analysis_panel = Panel(
                    "[bold]Cluster Health Analysis:[/bold]\n\n"
                    "📊 Overall Health Score: 87/100\n\n"
                    "[green]✅ Healthy Services:[/green]\n"
                    "• frontend: 3/3 pods running\n"
                    "• risk-agent: 2/2 pods running (avg response: 42ms)\n"
                    "• fraud-agent: 2/2 pods running\n\n"
                    "[yellow]⚠️ Optimization Opportunities:[/yellow]\n"
                    "• advisory-agent: Memory usage at 78% (consider scaling up)\n"
                    "• postgresql: CPU utilization at 65% (monitor)\n\n"
                    "[blue]💡 AI Recommendations:[/blue]\n"
                    "• Scale advisory-agent to 3 replicas for better performance\n"
                    "• Consider implementing HPA for variable workloads\n"
                    "• Database connection pooling optimization detected",
                    title="🤖 AI Cluster Analysis",
                    border_style="blue"
                )
                console.print(analysis_panel)
                
            elif "diagnose" in command:
                diagnose_panel = Panel(
                    "[bold]Risk Agent Diagnostic Results:[/bold]\n\n"
                    "[green]Performance Metrics:[/green]\n"
                    "• Average Response Time: 42ms ✅\n"
                    "• Success Rate: 99.97% ✅\n"
                    "• Memory Usage: 1.2GB / 2GB (60%)\n"
                    "• CPU Usage: 0.8 cores / 1 core (80%)\n\n"
                    "[yellow]Potential Issues:[/yellow]\n"
                    "• Gemini API rate limit approached (890/1000 RPM)\n"
                    "• Database connection pool 75% utilized\n\n"
                    "[blue]AI Recommendations:[/blue]\n"
                    "• Implement request caching for common risk patterns\n"
                    "• Consider load balancing across multiple Gemini keys\n"
                    "• Optimize database queries (detected N+1 pattern)",
                    title="🔍 Risk Agent Diagnosis",
                    border_style="yellow"
                )
                console.print(diagnose_panel)
                
            elif "optimize" in command:
                optimize_panel = Panel(
                    "[bold]Resource Optimization Recommendations:[/bold]\n\n"
                    "[green]💰 Cost Savings Identified:[/green]\n"
                    "• Monthly savings potential: $347 (18% reduction)\n\n"
                    "[blue]Specific Optimizations:[/blue]\n\n"
                    "1. [yellow]Right-size AI Agents:[/yellow]\n"
                    "   • advisory-agent: 2GB→1.5GB memory (-$45/month)\n"
                    "   • orchestration: 1GB→0.75GB memory (-$32/month)\n\n"
                    "2. [yellow]Implement HPA:[/yellow]\n"
                    "   • Scale down during low-traffic hours (-$120/month)\n"
                    "   • Handle peak loads more efficiently\n\n"
                    "3. [yellow]Gemini API Optimization:[/yellow]\n"
                    "   • Use gemini-1.5-flash for simple queries (-$150/month)\n"
                    "   • Implement response caching (reduce 30% calls)\n\n"
                    "[purple]Implementation Priority:[/purple]\n"
                    "🥇 Gemini optimization (immediate, high impact)\n"
                    "🥈 Resource right-sizing (1 week, medium impact)\n"
                    "🥉 HPA implementation (2 weeks, ongoing savings)",
                    title="⚡ Resource Optimization",
                    border_style="green"
                )
                console.print(optimize_panel)
            
            console.print()
        
        console.print("[green]🎯 kubectl-ai provides intelligent, AI-powered cluster management with automated optimization recommendations![/green]")
        console.print("\n[dim]Press Enter to continue...[/dim]")
        input()
    
    async def demo_complete_journey(self):
        """Demo 7: Complete transaction journey"""
        console.print("\n[bold blue]🚀 Demo 7: Complete Transaction Journey[/bold blue]")
        console.print("Following a transaction through the entire IntelliBank AI pipeline...")
        console.print()
        
        # Transaction setup
        customer = self.customers[0]
        transaction = DemoTransaction("TXN-JOURNEY", "CUST-001", 1200.00, "Best Buy", "San Francisco, CA")
        
        console.print(f"[green]Customer:[/green] {customer.name}")
        console.print(f"[green]Transaction:[/green] ${transaction.amount:,.2f} at {transaction.merchant}")
        console.print()
        
        # Step 1: Initial transaction processing
        console.print("[bold yellow]Step 1: Transaction Received[/bold yellow]")
        await asyncio.sleep(1)
        console.print("✅ Transaction data validated and encrypted")
        console.print("✅ Customer authentication verified")
        console.print()
        
        # Step 2: Risk assessment
        console.print("[bold yellow]Step 2: AI Risk Assessment[/bold yellow]")
        with console.status("[bold green]Risk Agent analyzing transaction...") as status:
            await asyncio.sleep(1.5)
        
        risk_score = 42
        console.print(f"✅ Risk Score: {risk_score}/100 (Low-Medium Risk)")
        console.print("✅ Pattern Analysis: Consistent with customer behavior")
        console.print("✅ Processing Time: 38ms")
        console.print()
        
        # Step 3: Fraud detection  
        console.print("[bold yellow]Step 3: Fraud Detection[/bold yellow]")
        with console.status("[bold green]ML + AI fraud analysis...") as status:
            await asyncio.sleep(2)
        
        console.print("✅ ML Model: 12.3% fraud probability (Legitimate)")
        console.print("✅ AI Analysis: Normal behavioral patterns detected")
        console.print("✅ Device/Location: Matches customer's known patterns")
        console.print()
        
        # Step 4: Orchestration decision
        console.print("[bold yellow]Step 4: Multi-Agent Decision[/bold yellow]")
        with console.status("[bold green]CrewAI orchestrating final decision...") as status:
            await asyncio.sleep(1.5)
        
        console.print("✅ Agent Consensus: APPROVE TRANSACTION")
        console.print("✅ Confidence Level: 91.2%")
        console.print("✅ Additional Insights: Electronics category spending noted")
        console.print()
        
        # Step 5: Transaction execution
        console.print("[bold yellow]Step 5: Transaction Execution[/bold yellow]")
        with console.status("[bold green]Processing payment...") as status:
            await asyncio.sleep(1)
        
        console.print("✅ Funds verified and reserved")
        console.print("✅ Merchant payment authorized")
        console.print("✅ Ledger updated with transaction")
        console.print("✅ Customer balance adjusted")
        console.print()
        
        # Step 6: Post-transaction services
        console.print("[bold yellow]Step 6: Value-Added Services[/bold yellow]")
        with console.status("[bold green]Generating insights and recommendations...") as status:
            await asyncio.sleep(2)
        
        insights_panel = Panel(
            "[bold]AI-Generated Insights:[/bold]\n\n"
            "📊 [blue]Spending Analysis:[/blue]\n"
            "• Electronics spending: $2,100 this year (+15% vs last year)\n"
            "• You're on track with your technology budget\n\n"
            "💡 [green]Personalized Recommendations:[/green]\n"
            "• Consider Best Buy credit card for electronics (2% cashback)\n"
            "• Extended warranty may be worth it for purchases >$1000\n"
            "• Similar customers also bought: laptop insurance\n\n"
            "💰 [purple]Financial Health:[/purple]\n"
            "• This purchase represents 7.6% of monthly income\n"
            "• Emergency fund remains healthy after purchase\n"
            "• No impact on your savings goals",
            title="🤖 AI Financial Insights",
            border_style="cyan"
        )
        console.print(insights_panel)
        
        # Step 7: Customer notification
        console.print("\n[bold yellow]Step 7: Customer Notification[/bold yellow]")
        console.print("✅ Real-time SMS notification sent")
        console.print("✅ Transaction appears in mobile app instantly")
        console.print("✅ Spending insights available in AI chat")
        console.print()
        
        # Journey summary
        summary_panel = Panel(
            "[bold]Complete Journey Summary:[/bold]\n\n"
            "[green]⏱️ Total Processing Time: 47ms[/green]\n"
            "[green]🤖 AI Agents Involved: 4 (Risk, Fraud, Advisory, Orchestration)[/green]\n"
            "[green]🔒 Security Checks: 12 (All passed)[/green]\n"
            "[green]💡 Insights Generated: 8[/green]\n"
            "[green]📱 Notifications Sent: 2[/green]\n\n"
            "[blue]The transaction was processed seamlessly with comprehensive\n"
            "AI analysis, fraud protection, and personalized insights -\n"
            "all while maintaining sub-50ms response times![/blue]",
            title="✨ IntelliBank Complete Journey",
            border_style="green"
        )
        console.print(summary_panel)
        
        console.print("\n[dim]Press Enter to continue...[/dim]")
        input()
    
    async def run_demo(self):
        """Run interactive demo"""
        await self.show_welcome_screen()
        
        while True:
            choice = self.show_demo_menu()
            
            if choice == "0":
                console.print("\n[bold blue]Thank you for exploring IntelliBank! 🏦✨[/bold blue]")
                console.print("[green]Built for the GKE Turns 10 Hackathon[/green]")
                break
            elif choice == "1":
                await self.demo_risk_assessment()
            elif choice == "2":
                await self.demo_fraud_detection()
            elif choice == "3":
                await self.demo_financial_advisory()
            elif choice == "4":
                await self.demo_multi_agent_orchestration()
            elif choice == "5":
                console.print("\n[yellow]Demo 5: Customer onboarding with KYC/AML would be shown here[/yellow]")
                console.print("[dim]Press Enter to continue...[/dim]")
                input()
            elif choice == "6":
                console.print("\n[yellow]Demo 6: Suspicious activity detection would be shown here[/yellow]")
                console.print("[dim]Press Enter to continue...[/dim]")
                input()
            elif choice == "7":
                await self.demo_complete_journey()
            elif choice == "8":
                await self.demo_ai_chat_interface()
            elif choice == "9":
                await self.demo_kubectl_ai()


async def main():
    """Main demo execution"""
    parser = argparse.ArgumentParser(description="IntelliBank Demo Runner")
    parser.add_argument("--base-url", default="http://localhost:8080", help="Base URL for services")
    parser.add_argument("--scenario", help="Run specific scenario (1-9)")
    
    args = parser.parse_args()
    
    demo = IntelliDemoRunner(args.base_url)
    
    if args.scenario:
        # Run specific scenario
        scenario_map = {
            "1": demo.demo_risk_assessment,
            "2": demo.demo_fraud_detection,
            "3": demo.demo_financial_advisory,
            "4": demo.demo_multi_agent_orchestration,
            "7": demo.demo_complete_journey,
            "8": demo.demo_ai_chat_interface,
            "9": demo.demo_kubectl_ai
        }
        
        if args.scenario in scenario_map:
            await demo.show_welcome_screen()
            await scenario_map[args.scenario]()
        else:
            console.print(f"[red]Unknown scenario: {args.scenario}[/red]")
    else:
        # Run interactive demo menu
        await demo.run_demo()


if __name__ == "__main__":
    asyncio.run(main())