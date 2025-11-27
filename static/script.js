// State
let showSources = true;

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    // Focus on input
    document.getElementById('questionInput').focus();
    
    // Enter to send (Shift+Enter for new line)
    document.getElementById('questionInput').addEventListener('keydown', function(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
});

// Send message
async function sendMessage() {
    const input = document.getElementById('questionInput');
    const question = input.value.trim();
    
    if (!question) return;
    
    // Disable input
    input.disabled = true;
    const sendButton = document.getElementById('sendButton');
    sendButton.disabled = true;
    document.getElementById('sendButtonText').style.display = 'none';
    document.getElementById('sendButtonLoader').style.display = 'inline-block';
    
    // Add question to chat
    addMessageToChat('question', question);
    
    // Clear input
    input.value = '';
    
    try {
        // Call API
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ question })
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.error) {
            addMessageToChat('error', data.error);
        } else {
            addMessageToChat('answer', data.answer, data.sources);
        }
        
    } catch (error) {
        console.error('Error:', error);
        addMessageToChat('error', `Failed to get response: ${error.message}`);
    } finally {
        // Re-enable input
        input.disabled = false;
        sendButton.disabled = false;
        document.getElementById('sendButtonText').style.display = 'inline';
        document.getElementById('sendButtonLoader').style.display = 'none';
        input.focus();
    }
}

// Add message to chat display
function addMessageToChat(type, content, sources = []) {
    const chatMessages = document.getElementById('chatMessages');
    
    // Remove welcome message if present
    const welcomeMsg = chatMessages.querySelector('.welcome-message');
    if (welcomeMsg) {
        welcomeMsg.remove();
    }
    
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message';
    
    if (type === 'question') {
        messageDiv.innerHTML = `
            <div class="message-question">
                <strong>You:</strong> ${escapeHtml(content)}
            </div>
        `;
    } else if (type === 'answer') {
        let sourcesHtml = '';
        if (sources && sources.length > 0 && showSources) {
            sourcesHtml = '<div class="sources"><h4>📚 Sources:</h4>';
            sources.forEach(source => {
                let citation = `${source.regulation} - ${source.article}`;
                if (source.paragraph) {
                    citation += `, Para ${source.paragraph}`;
                }
                if (source.point) {
                    citation += `, Point ${source.point}`;
                }
                
                let extraInfo = '';
                if (source.country) {
                    extraInfo = `<br><strong>Country:</strong> ${source.country} (${source.risk_status} Risk)`;
                }
                
                sourcesHtml += `
                    <div class="source-item">
                        <strong>[${source.score}]</strong> ${escapeHtml(citation)}
                        <div class="source-meta">Section: ${escapeHtml(source.section)}${extraInfo}</div>
                        <div class="source-text">${escapeHtml(source.text_preview)}</div>
                    </div>
                `;
            });
            sourcesHtml += '</div>';
        }
        
        messageDiv.innerHTML = `
            <div class="message-answer">
                <strong>Assistant:</strong>
                <div class="answer-text">${formatAnswer(content)}</div>
                ${sourcesHtml}
            </div>
        `;
    } else if (type === 'error') {
        messageDiv.innerHTML = `
            <div class="error-message">
                <strong>Error:</strong> ${escapeHtml(content)}
            </div>
        `;
    }
    
    chatMessages.appendChild(messageDiv);
    
    // Scroll to bottom
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Format answer text (preserve line breaks, handle special formatting)
function formatAnswer(text) {
    // Escape HTML first
    text = escapeHtml(text);
    
    // Convert **bold** to <strong>
    text = text.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    
    // Convert bullet points
    text = text.replace(/^- (.+)$/gm, '• $1');
    
    // Convert line breaks
    text = text.replace(/\n/g, '<br>');
    
    return text;
}

// Escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Clear history
async function clearHistory() {
    if (!confirm('Clear chat history?')) return;
    
    try {
        await fetch('/api/history/clear', {
            method: 'POST'
        });
        
        // Clear UI
        const chatMessages = document.getElementById('chatMessages');
        chatMessages.innerHTML = `
            <div class="welcome-message">
                <h2>Welcome! 👋</h2>
                <p>Ask me anything about EUDR regulations:</p>
                <ul>
                    <li>What commodities are covered?</li>
                    <li>What are the due diligence requirements?</li>
                    <li>What countries are classified as low risk?</li>
                    <li>What are the geolocation requirements?</li>
                </ul>
            </div>
        `;
    } catch (error) {
        console.error('Error clearing history:', error);
        alert('Failed to clear history');
    }
}

// Toggle sources display
function toggleSources() {
    showSources = !showSources;
    const sourcesElements = document.querySelectorAll('.sources');
    sourcesElements.forEach(el => {
        el.style.display = showSources ? 'block' : 'none';
    });
}

// Check health on load
async function checkHealth() {
    try {
        const response = await fetch('/api/health');
        const data = await response.json();
        console.log('Health check:', data);
    } catch (error) {
        console.error('Health check failed:', error);
    }
}

// Run health check
checkHealth();
