/**
 * IntelliBank AI Assistant Chat Interface
 */

class AIAssistant {
    constructor() {
        this.isInitialized = false;
        this.isProcessing = false;
        this.conversationHistory = [];
        this.apiEndpoint = '/api/ai/chat';
        this.orchestrationEndpoint = '/api/orchestrate';
        
        this.init();
    }

    init() {
        if (this.isInitialized) return;
        
        this.chatContainer = document.getElementById('ai-chat-container');
        this.chatMessages = document.getElementById('chat-messages');
        this.chatInput = document.getElementById('ai-chat-input');
        this.sendButton = document.getElementById('send-ai-message');
        this.toggleButton = document.getElementById('toggle-ai-chat');
        this.insightsBadge = document.getElementById('ai-insights-badge');
        
        this.bindEvents();
        this.loadStoredConversation();
        this.isInitialized = true;
        
        console.log('IntelliBank AI Assistant initialized');
    }

    bindEvents() {
        // Toggle chat visibility
        this.toggleButton.addEventListener('click', () => {
            this.toggleChat();
        });

        // Send message on button click
        this.sendButton.addEventListener('click', () => {
            this.sendMessage();
        });

        // Send message on Enter key
        this.chatInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });

        // Auto-resize chat input
        this.chatInput.addEventListener('input', () => {
            this.autoResizeInput();
        });
    }

    toggleChat() {
        const isVisible = this.chatContainer.style.display !== 'none';
        this.chatContainer.style.display = isVisible ? 'none' : 'block';
        
        if (!isVisible) {
            this.chatInput.focus();
            this.scrollToBottom();
        }
    }

    async sendMessage() {
        if (this.isProcessing) return;
        
        const message = this.chatInput.value.trim();
        if (!message) return;

        this.isProcessing = true;
        this.chatInput.value = '';
        this.sendButton.disabled = true;

        // Add user message to chat
        this.addMessage('user', message);
        
        // Show typing indicator
        const typingIndicator = this.addTypingIndicator();

        try {
            // Determine if this is a complex request requiring orchestration
            const requiresOrchestration = this.requiresMultiAgentAnalysis(message);
            
            let response;
            if (requiresOrchestration) {
                response = await this.sendOrchestrationRequest(message);
            } else {
                response = await this.sendChatRequest(message);
            }

            // Remove typing indicator
            this.removeTypingIndicator(typingIndicator);

            // Add AI response to chat
            this.addMessage('ai', response.message, response.insights);

            // Update insights badge if insights available
            if (response.insights && response.insights.length > 0) {
                this.updateInsightsBadge(response.insights.length);
            }

            // Store conversation
            this.storeConversation();

        } catch (error) {
            console.error('AI Assistant error:', error);
            this.removeTypingIndicator(typingIndicator);
            this.addMessage('ai', 'I apologize, but I encountered an error processing your request. Please try again.', null, true);
        } finally {
            this.isProcessing = false;
            this.sendButton.disabled = false;
            this.chatInput.focus();
        }
    }

    requiresMultiAgentAnalysis(message) {
        const orchestrationKeywords = [
            'analyze', 'comprehensive', 'detailed analysis', 'full report',
            'risk assessment', 'fraud check', 'investment advice',
            'financial planning', 'portfolio', 'spending analysis'
        ];
        
        const lowerMessage = message.toLowerCase();
        return orchestrationKeywords.some(keyword => lowerMessage.includes(keyword));
    }

    async sendChatRequest(message) {
        const response = await fetch(this.apiEndpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${this.getAuthToken()}`
            },
            body: JSON.stringify({
                message: message,
                conversation_history: this.conversationHistory.slice(-10), // Last 10 messages
                user_context: this.getUserContext()
            })
        });

        if (!response.ok) {
            throw new Error(`Chat request failed: ${response.status}`);
        }

        return await response.json();
    }

    async sendOrchestrationRequest(message) {
        // Determine which agents to involve based on message content
        const agents = this.determineRequiredAgents(message);
        
        const response = await fetch(this.orchestrationEndpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${this.getAuthToken()}`
            },
            body: JSON.stringify({
                user_id: this.getUserId(),
                task_type: this.determineTaskType(message),
                agents: agents,
                collaboration_type: 'sequential',
                task_description: message,
                context_data: this.getUserContext(),
                priority: 5
            })
        });

        if (!response.ok) {
            throw new Error(`Orchestration request failed: ${response.status}`);
        }

        const orchestrationResult = await response.json();
        
        return {
            message: this.formatOrchestrationResponse(orchestrationResult),
            insights: orchestrationResult.insights || []
        };
    }

    determineRequiredAgents(message) {
        const agents = [];
        const lowerMessage = message.toLowerCase();
        
        if (lowerMessage.includes('risk') || lowerMessage.includes('assess')) {
            agents.push('risk_assessment');
        }
        if (lowerMessage.includes('fraud') || lowerMessage.includes('suspicious')) {
            agents.push('fraud_detection');
        }
        if (lowerMessage.includes('invest') || lowerMessage.includes('advice') || 
            lowerMessage.includes('recommend') || lowerMessage.includes('plan')) {
            agents.push('financial_advisory');
        }
        
        // Default to comprehensive analysis if no specific agents identified
        if (agents.length === 0) {
            agents.push('risk_assessment', 'fraud_detection', 'financial_advisory');
        }
        
        return agents;
    }

    determineTaskType(message) {
        const lowerMessage = message.toLowerCase();
        
        if (lowerMessage.includes('fraud') || lowerMessage.includes('suspicious')) {
            return 'fraud_investigation';
        }
        if (lowerMessage.includes('invest') || lowerMessage.includes('portfolio')) {
            return 'investment_planning';
        }
        if (lowerMessage.includes('risk')) {
            return 'risk_assessment';
        }
        if (lowerMessage.includes('budget') || lowerMessage.includes('spending')) {
            return 'budget_optimization';
        }
        
        return 'comprehensive_analysis';
    }

    formatOrchestrationResponse(orchestrationResult) {
        let message = "Based on my comprehensive analysis:\n\n";
        
        // Add key recommendations
        if (orchestrationResult.recommendations && orchestrationResult.recommendations.length > 0) {
            message += "**Key Recommendations:**\n";
            orchestrationResult.recommendations.forEach((rec, index) => {
                message += `${index + 1}. ${rec}\n`;
            });
            message += "\n";
        }
        
        // Add confidence information
        if (orchestrationResult.confidence_score) {
            const confidencePercent = Math.round(orchestrationResult.confidence_score * 100);
            message += `**Analysis Confidence:** ${confidencePercent}%\n\n`;
        }
        
        // Add agent involvement
        if (orchestrationResult.agents_involved) {
            const agentNames = orchestrationResult.agents_involved.map(agent => {
                switch(agent) {
                    case 'risk_assessment': return 'Risk Assessment';
                    case 'fraud_detection': return 'Fraud Detection';
                    case 'financial_advisory': return 'Financial Advisory';
                    default: return agent;
                }
            });
            message += `*Analysis provided by: ${agentNames.join(', ')} agents*`;
        }
        
        return message;
    }

    addMessage(sender, content, insights = null, isError = false) {
        const messageDiv = document.createElement('div');
        messageDiv.className = sender === 'user' ? 'user-message' : 'ai-message';
        
        if (isError) {
            messageDiv.classList.add('error-message');
        }

        const timestamp = new Date().toLocaleTimeString();
        
        if (sender === 'user') {
            messageDiv.innerHTML = `
                <div class="message-content user-content">
                    ${this.escapeHtml(content)}
                    <small class="message-timestamp">${timestamp}</small>
                </div>
                <span class="material-icons user-avatar">person</span>
            `;
        } else {
            let insightsHtml = '';
            if (insights && insights.length > 0) {
                insightsHtml = `
                    <div class="ai-insights mt-2">
                        <small class="text-muted">💡 ${insights.length} insights generated</small>
                        <div class="insights-preview">
                            ${insights.slice(0, 3).map(insight => `
                                <div class="insight-item">
                                    <span class="insight-title">${insight.title}</span>
                                    <span class="insight-confidence">${Math.round(insight.confidence * 100)}%</span>
                                </div>
                            `).join('')}
                        </div>
                    </div>
                `;
            }
            
            messageDiv.innerHTML = `
                <span class="material-icons ai-avatar">psychology</span>
                <div class="message-content ai-content">
                    ${this.formatMarkdown(content)}
                    ${insightsHtml}
                    <small class="message-timestamp">${timestamp}</small>
                </div>
            `;
        }

        this.chatMessages.appendChild(messageDiv);
        this.scrollToBottom();

        // Store in conversation history
        this.conversationHistory.push({
            sender,
            content,
            timestamp: new Date().toISOString(),
            insights
        });
    }

    addTypingIndicator() {
        const typingDiv = document.createElement('div');
        typingDiv.className = 'ai-message typing-indicator';
        typingDiv.innerHTML = `
            <span class="material-icons ai-avatar">psychology</span>
            <div class="message-content ai-content">
                <div class="typing-animation">
                    <span></span>
                    <span></span>
                    <span></span>
                </div>
                <small class="text-muted">AI is thinking...</small>
            </div>
        `;

        this.chatMessages.appendChild(typingDiv);
        this.scrollToBottom();
        return typingDiv;
    }

    removeTypingIndicator(indicator) {
        if (indicator && indicator.parentNode) {
            indicator.parentNode.removeChild(indicator);
        }
    }

    updateInsightsBadge(count) {
        if (this.insightsBadge) {
            this.insightsBadge.textContent = `${count} AI Insights Available`;
            this.insightsBadge.style.display = 'inline-block';
        }
    }

    scrollToBottom() {
        this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
    }

    autoResizeInput() {
        this.chatInput.style.height = 'auto';
        this.chatInput.style.height = Math.min(this.chatInput.scrollHeight, 120) + 'px';
    }

    formatMarkdown(text) {
        // Simple markdown formatting
        return text
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/\n/g, '<br>');
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    getAuthToken() {
        // Get JWT token from session storage or cookie
        return sessionStorage.getItem('auth_token') || 
               this.getCookie('auth_token') || '';
    }

    getUserId() {
        // Extract user ID from token or session
        return sessionStorage.getItem('user_id') || 'anonymous';
    }

    getUserContext() {
        // Get current user context for AI analysis
        return {
            account_id: window.accountId || null,
            current_balance: window.currentBalance || null,
            recent_transactions: window.recentTransactions || [],
            page: 'dashboard'
        };
    }

    getCookie(name) {
        const value = `; ${document.cookie}`;
        const parts = value.split(`; ${name}=`);
        if (parts.length === 2) return parts.pop().split(';').shift();
        return null;
    }

    storeConversation() {
        try {
            sessionStorage.setItem('ai_conversation', JSON.stringify(this.conversationHistory));
        } catch (error) {
            console.warn('Failed to store conversation:', error);
        }
    }

    loadStoredConversation() {
        try {
            const stored = sessionStorage.getItem('ai_conversation');
            if (stored) {
                this.conversationHistory = JSON.parse(stored);
                
                // Restore chat messages (limit to last 10)
                const recentMessages = this.conversationHistory.slice(-10);
                recentMessages.forEach(msg => {
                    if (msg.sender !== 'system') {
                        this.addMessage(msg.sender, msg.content, msg.insights);
                    }
                });
            }
        } catch (error) {
            console.warn('Failed to load stored conversation:', error);
            this.conversationHistory = [];
        }
    }
}

// Initialize AI Assistant when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.aiAssistant = new AIAssistant();
});

// Quick action functions for common requests
function requestFinancialAnalysis() {
    if (window.aiAssistant) {
        window.aiAssistant.chatInput.value = 'Please provide a comprehensive analysis of my financial situation';
        window.aiAssistant.sendMessage();
        window.aiAssistant.toggleChat();
    }
}

function checkForFraud() {
    if (window.aiAssistant) {
        window.aiAssistant.chatInput.value = 'Check my recent transactions for any suspicious or fraudulent activity';
        window.aiAssistant.sendMessage();
        window.aiAssistant.toggleChat();
    }
}

function getInvestmentAdvice() {
    if (window.aiAssistant) {
        window.aiAssistant.chatInput.value = 'Provide investment recommendations based on my financial profile';
        window.aiAssistant.sendMessage();
        window.aiAssistant.toggleChat();
    }
}