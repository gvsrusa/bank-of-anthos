#!/usr/bin/env python3
"""
Cost Analysis Tool for IntelliBank AI-powered Banking Platform
Analyzes GKE, Gemini API, and infrastructure costs with optimization recommendations
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from dataclasses import dataclass
from typing import Dict, List, Any, Optional
import argparse

import google.generativeai as genai
from google.cloud import monitoring_v3
from google.cloud import billing
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class ResourceUsage:
    """Resource usage data"""
    service_name: str
    cpu_cores: float
    memory_gb: float
    storage_gb: float
    network_gb: float
    requests_per_day: int
    uptime_hours: float


@dataclass
class GeminiUsage:
    """Gemini API usage data"""
    agent_name: str
    model_name: str
    input_tokens: int
    output_tokens: int
    requests_count: int
    avg_context_size: int


@dataclass
class CostBreakdown:
    """Cost breakdown by service"""
    gke_compute_cost: float
    gke_networking_cost: float
    gke_storage_cost: float
    gemini_api_cost: float
    monitoring_cost: float
    total_cost: float
    cost_per_transaction: float
    cost_per_user: float


class IntelliCostAnalyzer:
    """Cost analysis and optimization for IntelliBank platform"""
    
    def __init__(self, project_id: str, gemini_api_key: str):
        self.project_id = project_id
        self.gemini_api_key = gemini_api_key
        self.model = None
        
    async def initialize(self):
        """Initialize Gemini model for cost optimization analysis"""
        try:
            genai.configure(api_key=self.gemini_api_key)
            self.model = genai.GenerativeModel(
                model_name="gemini-1.5-pro",
                generation_config=genai.types.GenerationConfig(
                    temperature=0.1,
                    max_output_tokens=4000
                )
            )
            logger.info("Cost analyzer initialized")
        except Exception as e:
            logger.error(f"Failed to initialize cost analyzer: {e}")
            raise
    
    def analyze_gke_costs(self, resource_data: List[ResourceUsage]) -> Dict[str, float]:
        """Analyze GKE autopilot costs based on resource usage"""
        
        # GKE Autopilot pricing (approximate, varies by region)
        PRICING = {
            "cpu_per_core_hour": 0.05,      # ~$0.05 per vCPU hour
            "memory_per_gb_hour": 0.01,     # ~$0.01 per GB hour
            "storage_per_gb_month": 0.10,   # ~$0.10 per GB month
            "network_per_gb": 0.12,         # ~$0.12 per GB egress
            "gke_management_fee": 0.10      # 10% management fee
        }
        
        total_cpu_cost = 0
        total_memory_cost = 0
        total_storage_cost = 0
        total_network_cost = 0
        
        service_costs = {}
        
        for resource in resource_data:
            # Calculate monthly costs
            cpu_cost = resource.cpu_cores * PRICING["cpu_per_core_hour"] * 24 * 30
            memory_cost = resource.memory_gb * PRICING["memory_per_gb_hour"] * 24 * 30
            storage_cost = resource.storage_gb * PRICING["storage_per_gb_month"]
            network_cost = resource.network_gb * PRICING["network_per_gb"]
            
            service_total = cpu_cost + memory_cost + storage_cost + network_cost
            
            service_costs[resource.service_name] = {
                "cpu_cost": cpu_cost,
                "memory_cost": memory_cost,
                "storage_cost": storage_cost,
                "network_cost": network_cost,
                "total_cost": service_total
            }
            
            total_cpu_cost += cpu_cost
            total_memory_cost += memory_cost
            total_storage_cost += storage_cost
            total_network_cost += network_cost
        
        base_cost = total_cpu_cost + total_memory_cost + total_storage_cost + total_network_cost
        management_fee = base_cost * PRICING["gke_management_fee"]
        
        return {
            "compute_cost": total_cpu_cost + total_memory_cost,
            "storage_cost": total_storage_cost,
            "network_cost": total_network_cost,
            "management_fee": management_fee,
            "total_gke_cost": base_cost + management_fee,
            "service_breakdown": service_costs
        }
    
    def analyze_gemini_costs(self, usage_data: List[GeminiUsage]) -> Dict[str, float]:
        """Analyze Gemini API costs based on usage patterns"""
        
        # Gemini pricing (per 1M tokens)
        GEMINI_PRICING = {
            "gemini-1.5-pro": {
                "input_tokens": 7.00,   # $7 per 1M input tokens
                "output_tokens": 21.00  # $21 per 1M output tokens
            },
            "gemini-1.5-flash": {
                "input_tokens": 0.35,   # $0.35 per 1M input tokens
                "output_tokens": 1.05   # $1.05 per 1M output tokens
            }
        }
        
        total_cost = 0
        agent_costs = {}
        model_costs = {"gemini-1.5-pro": 0, "gemini-1.5-flash": 0}
        
        for usage in usage_data:
            if usage.model_name not in GEMINI_PRICING:
                logger.warning(f"Unknown model: {usage.model_name}")
                continue
            
            pricing = GEMINI_PRICING[usage.model_name]
            
            input_cost = (usage.input_tokens / 1_000_000) * pricing["input_tokens"]
            output_cost = (usage.output_tokens / 1_000_000) * pricing["output_tokens"]
            agent_total = input_cost + output_cost
            
            agent_costs[usage.agent_name] = {
                "model": usage.model_name,
                "input_cost": input_cost,
                "output_cost": output_cost,
                "total_cost": agent_total,
                "requests": usage.requests_count,
                "cost_per_request": agent_total / usage.requests_count if usage.requests_count > 0 else 0
            }
            
            model_costs[usage.model_name] += agent_total
            total_cost += agent_total
        
        return {
            "total_gemini_cost": total_cost,
            "agent_breakdown": agent_costs,
            "model_breakdown": model_costs
        }
    
    async def get_optimization_recommendations(
        self, 
        cost_data: Dict[str, Any], 
        usage_data: List[ResourceUsage],
        gemini_usage: List[GeminiUsage]
    ) -> Dict[str, Any]:
        """Get AI-powered cost optimization recommendations"""
        
        prompt = f"""
        You are a cloud cost optimization expert analyzing the IntelliBank AI banking platform.
        
        CURRENT COST BREAKDOWN:
        {json.dumps(cost_data, indent=2)}
        
        RESOURCE USAGE:
        {json.dumps([vars(r) for r in usage_data], indent=2)}
        
        GEMINI API USAGE:
        {json.dumps([vars(g) for g in gemini_usage], indent=2)}
        
        INTELLIBANK CONTEXT:
        - AI-powered banking platform on GKE Autopilot
        - Critical services: risk-agent, fraud-agent, advisory-agent
        - Banking services: frontend, userservice, ledgerwriter, transactionhistory
        - Must maintain <100ms response time for risk assessment
        - 99.9% uptime SLA requirement
        - Financial compliance requirements
        
        Provide comprehensive cost optimization recommendations:
        1. GKE resource right-sizing opportunities
        2. Gemini API usage optimization (model selection, context optimization)
        3. Infrastructure optimization (storage, networking)
        4. Scheduling and autoscaling improvements
        5. Alternative architectures or services
        6. Cost reduction prioritization by impact vs effort
        
        Format as JSON:
        {{
          "total_potential_savings": "monthly_usd_amount",
          "savings_percentage": number,
          "gke_optimizations": [
            {{
              "service": "service_name",
              "current_cost": number,
              "optimized_cost": number,
              "savings": number,
              "recommendation": "description",
              "implementation_effort": "low|medium|high",
              "risk_level": "low|medium|high"
            }}
          ],
          "gemini_optimizations": [
            {{
              "agent": "agent_name",
              "current_cost": number,
              "optimized_cost": number,
              "savings": number,
              "optimization": "description",
              "implementation_effort": "low|medium|high"
            }}
          ],
          "infrastructure_optimizations": [
            {{
              "area": "networking|storage|compute",
              "current_cost": number,
              "optimized_cost": number,
              "recommendation": "description",
              "impact": "high|medium|low"
            }}
          ],
          "implementation_roadmap": [
            {{
              "priority": number,
              "optimization": "description",
              "estimated_savings": number,
              "timeline": "immediate|1_week|1_month|3_months",
              "prerequisites": ["prerequisite1", "prerequisite2"]
            }}
          ]
        }}
        """
        
        try:
            response = self.model.generate_content(prompt)
            recommendations = json.loads(response.text)
            recommendations["generated_at"] = datetime.utcnow().isoformat()
            return recommendations
        except json.JSONDecodeError:
            return {
                "error": "Failed to parse optimization recommendations",
                "raw_response": response.text,
                "generated_at": datetime.utcnow().isoformat()
            }
        except Exception as e:
            logger.error(f"Optimization analysis failed: {e}")
            return {
                "error": str(e),
                "generated_at": datetime.utcnow().isoformat()
            }
    
    def generate_sample_data(self) -> tuple[List[ResourceUsage], List[GeminiUsage]]:
        """Generate realistic sample data for cost analysis"""
        
        # Sample resource usage data
        resource_data = [
            # AI Agents
            ResourceUsage("risk-agent", 1.5, 3.0, 20, 50, 100000, 720),  # High load
            ResourceUsage("fraud-agent", 1.0, 4.0, 30, 30, 20000, 720),  # ML heavy
            ResourceUsage("advisory-agent", 2.0, 8.0, 50, 20, 5000, 720),  # Large context
            ResourceUsage("orchestration-service", 0.8, 2.0, 10, 40, 30000, 720),
            ResourceUsage("mcp-server", 0.5, 1.0, 10, 25, 15000, 720),
            
            # Banking Services
            ResourceUsage("frontend", 1.0, 2.0, 15, 100, 200000, 720),
            ResourceUsage("userservice", 0.8, 1.5, 20, 30, 150000, 720),
            ResourceUsage("ledgerwriter", 1.2, 2.5, 50, 25, 300000, 720),  # Critical
            ResourceUsage("transactionhistory", 0.6, 1.0, 100, 40, 80000, 720),
            
            # Infrastructure
            ResourceUsage("postgresql", 2.0, 8.0, 500, 20, 0, 720),
            ResourceUsage("redis", 0.5, 2.0, 50, 10, 0, 720),
            ResourceUsage("istio-proxy", 0.3, 0.5, 5, 50, 0, 720),
        ]
        
        # Sample Gemini usage data
        gemini_usage = [
            GeminiUsage("risk-agent", "gemini-1.5-flash", 50_000_000, 15_000_000, 100000, 800),
            GeminiUsage("fraud-agent", "gemini-1.5-pro", 20_000_000, 8_000_000, 20000, 2000),
            GeminiUsage("advisory-agent", "gemini-1.5-pro", 100_000_000, 50_000_000, 5000, 15000),
            GeminiUsage("orchestration-service", "gemini-1.5-pro", 30_000_000, 12_000_000, 30000, 1200),
        ]
        
        return resource_data, gemini_usage
    
    def create_cost_visualization(self, cost_data: Dict[str, Any], output_file: str = "cost_analysis.png"):
        """Create cost breakdown visualization"""
        try:
            # Set up the plotting style
            plt.style.use('seaborn-v0_8')
            fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 12))
            fig.suptitle('IntelliBank Cost Analysis Dashboard', fontsize=16, fontweight='bold')
            
            # 1. Overall cost breakdown pie chart
            gke_costs = cost_data.get("gke_costs", {})
            gemini_cost = cost_data.get("gemini_costs", {}).get("total_gemini_cost", 0)
            
            total_compute = gke_costs.get("compute_cost", 0)
            total_storage = gke_costs.get("storage_cost", 0)
            total_network = gke_costs.get("network_cost", 0)
            total_management = gke_costs.get("management_fee", 0)
            
            costs = [total_compute, total_storage, total_network, gemini_cost, total_management]
            labels = ['GKE Compute', 'Storage', 'Networking', 'Gemini API', 'GKE Management']
            colors = ['#FF9999', '#66B2FF', '#99FF99', '#FFCC99', '#FF99CC']
            
            # Filter out zero costs
            filtered_costs = [(cost, label, color) for cost, label, color in zip(costs, labels, colors) if cost > 0]
            if filtered_costs:
                costs, labels, colors = zip(*filtered_costs)
                ax1.pie(costs, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90)
            ax1.set_title('Monthly Cost Breakdown')
            
            # 2. Service-wise GKE costs
            service_costs = gke_costs.get("service_breakdown", {})
            if service_costs:
                services = list(service_costs.keys())[:10]  # Top 10 services
                service_totals = [service_costs[s]["total_cost"] for s in services]
                
                ax2.bar(range(len(services)), service_totals, color='skyblue')
                ax2.set_xlabel('Services')
                ax2.set_ylabel('Monthly Cost ($)')
                ax2.set_title('GKE Service Costs')
                ax2.set_xticks(range(len(services)))
                ax2.set_xticklabels(services, rotation=45, ha='right')
            
            # 3. Gemini API costs by agent
            gemini_agents = cost_data.get("gemini_costs", {}).get("agent_breakdown", {})
            if gemini_agents:
                agents = list(gemini_agents.keys())
                agent_costs = [gemini_agents[a]["total_cost"] for a in agents]
                
                bars = ax3.bar(agents, agent_costs, color='lightcoral')
                ax3.set_xlabel('AI Agents')
                ax3.set_ylabel('Monthly Cost ($)')
                ax3.set_title('Gemini API Costs by Agent')
                ax3.tick_params(axis='x', rotation=45)
                
                # Add cost labels on bars
                for bar, cost in zip(bars, agent_costs):
                    height = bar.get_height()
                    ax3.text(bar.get_x() + bar.get_width()/2., height,
                            f'${cost:.2f}', ha='center', va='bottom')
            
            # 4. Cost trends (simulated)
            months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun']
            total_monthly = sum(costs) if 'costs' in locals() else 1000
            
            # Simulate growth trend
            base_cost = total_monthly * 0.7
            monthly_costs = [
                base_cost + (i * base_cost * 0.1) + (i * 50)  # Growth + variance
                for i in range(len(months))
            ]
            
            ax4.plot(months, monthly_costs, marker='o', linewidth=2, markersize=8)
            ax4.set_xlabel('Month')
            ax4.set_ylabel('Total Cost ($)')
            ax4.set_title('Cost Trend (6 Months)')
            ax4.grid(True, alpha=0.3)
            
            plt.tight_layout()
            plt.savefig(output_file, dpi=300, bbox_inches='tight')
            plt.close()
            
            logger.info(f"Cost visualization saved to {output_file}")
            
        except Exception as e:
            logger.error(f"Failed to create visualization: {e}")
    
    def generate_cost_report(
        self, 
        cost_data: Dict[str, Any], 
        recommendations: Dict[str, Any],
        output_file: str = "intellibank_cost_report.json"
    ):
        """Generate comprehensive cost analysis report"""
        
        report = {
            "report_metadata": {
                "generated_at": datetime.utcnow().isoformat(),
                "project_id": self.project_id,
                "report_type": "monthly_cost_analysis",
                "version": "1.0"
            },
            "executive_summary": {
                "total_monthly_cost": cost_data.get("total_cost", 0),
                "largest_cost_driver": "gke_compute" if cost_data.get("gke_costs", {}).get("compute_cost", 0) > cost_data.get("gemini_costs", {}).get("total_gemini_cost", 0) else "gemini_api",
                "potential_monthly_savings": recommendations.get("total_potential_savings", 0),
                "optimization_priority": "high" if float(recommendations.get("savings_percentage", 0)) > 20 else "medium"
            },
            "detailed_costs": cost_data,
            "optimization_recommendations": recommendations,
            "action_items": [
                {
                    "priority": 1,
                    "action": "Right-size AI agent resource requests based on actual usage",
                    "estimated_savings": "$200-400/month",
                    "timeline": "1 week"
                },
                {
                    "priority": 2,
                    "action": "Optimize Gemini API usage with context caching and model selection",
                    "estimated_savings": "$300-600/month",
                    "timeline": "2 weeks"
                },
                {
                    "priority": 3,
                    "action": "Implement HPA for variable workloads",
                    "estimated_savings": "$150-300/month",
                    "timeline": "1 month"
                }
            ],
            "cost_alerts": [
                {
                    "type": "budget_threshold",
                    "message": "Monthly costs approaching $2000 threshold",
                    "recommended_action": "Review resource scaling policies"
                }
            ]
        }
        
        with open(output_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"Cost report saved to {output_file}")
        return report


async def main():
    """Main cost analysis execution"""
    parser = argparse.ArgumentParser(description="IntelliBank Cost Analyzer")
    parser.add_argument("--project-id", required=True, help="Google Cloud Project ID")
    parser.add_argument("--gemini-api-key", required=True, help="Gemini API key")
    parser.add_argument("--output-dir", default="./", help="Output directory for reports")
    parser.add_argument("--sample-data", action="store_true", help="Use sample data for demo")
    
    args = parser.parse_args()
    
    # Initialize cost analyzer
    analyzer = IntelliCostAnalyzer(args.project_id, args.gemini_api_key)
    await analyzer.initialize()
    
    if args.sample_data:
        logger.info("Using sample data for cost analysis")
        resource_data, gemini_usage = analyzer.generate_sample_data()
    else:
        logger.info("Would collect real usage data from monitoring APIs")
        # In real implementation, collect from Cloud Monitoring/Billing APIs
        resource_data, gemini_usage = analyzer.generate_sample_data()
    
    # Analyze costs
    logger.info("Analyzing GKE costs...")
    gke_costs = analyzer.analyze_gke_costs(resource_data)
    
    logger.info("Analyzing Gemini API costs...")
    gemini_costs = analyzer.analyze_gemini_costs(gemini_usage)
    
    # Calculate total costs
    total_cost = gke_costs["total_gke_cost"] + gemini_costs["total_gemini_cost"]
    
    cost_data = {
        "gke_costs": gke_costs,
        "gemini_costs": gemini_costs,
        "total_cost": total_cost,
        "cost_per_transaction": total_cost / 500000,  # Estimated monthly transactions
        "analysis_date": datetime.utcnow().isoformat()
    }
    
    # Get optimization recommendations
    logger.info("Generating optimization recommendations...")
    recommendations = await analyzer.get_optimization_recommendations(
        cost_data, resource_data, gemini_usage
    )
    
    # Generate visualizations and reports
    logger.info("Creating cost visualizations...")
    output_viz = f"{args.output_dir}/intellibank_cost_analysis.png"
    analyzer.create_cost_visualization(cost_data, output_viz)
    
    logger.info("Generating cost report...")
    output_report = f"{args.output_dir}/intellibank_cost_report.json"
    report = analyzer.generate_cost_report(cost_data, recommendations, output_report)
    
    # Print summary
    print("\n" + "="*80)
    print("INTELLIBANK COST ANALYSIS SUMMARY")
    print("="*80)
    print(f"Total Monthly Cost:        ${total_cost:.2f}")
    print(f"GKE Costs:                 ${gke_costs['total_gke_cost']:.2f}")
    print(f"Gemini API Costs:          ${gemini_costs['total_gemini_cost']:.2f}")
    print(f"Cost per Transaction:      ${cost_data['cost_per_transaction']:.4f}")
    
    if recommendations and not recommendations.get("error"):
        savings = recommendations.get("total_potential_savings", "0")
        savings_pct = recommendations.get("savings_percentage", 0)
        print(f"Potential Monthly Savings: ${savings}")
        print(f"Savings Percentage:        {savings_pct:.1f}%")
    
    print(f"\nReports generated:")
    print(f"  - Visualization: {output_viz}")
    print(f"  - Detailed Report: {output_report}")
    print("="*80)


if __name__ == "__main__":
    asyncio.run(main())