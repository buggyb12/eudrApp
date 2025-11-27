#!/usr/bin/env python3
"""
Flask web application for EUDR Chat Assistant
Deployable on Railway.app
"""
import os
import json
from datetime import datetime
from typing import List, Dict, Any
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_cors import CORS
from dotenv import load_dotenv
from pinecone import Pinecone
from openai import OpenAI
import anthropic

# Load environment variables
load_dotenv()

# Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "eudr-full")
EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-20250514")
TOP_K_RESULTS = int(os.getenv("TOP_K_RESULTS", "5"))
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")

# Authentication (hardcoded for simplicity)
VALID_USERNAME = "leona_deloitte"
VALID_PASSWORD = "deloitte_2025_complicatedpassword!"

# Validate environment
required_vars = {
    "OPENAI_API_KEY": OPENAI_API_KEY,
    "PINECONE_API_KEY": PINECONE_API_KEY,
    "ANTHROPIC_API_KEY": ANTHROPIC_API_KEY
}

missing_vars = [k for k, v in required_vars.items() if not v]
if missing_vars:
    raise ValueError(f"Missing required environment variables: {', '.join(missing_vars)}")

# Initialize Flask app
app = Flask(__name__)
app.secret_key = SECRET_KEY
CORS(app)

# Initialize clients
openai_client = OpenAI(api_key=OPENAI_API_KEY)
pc = Pinecone(api_key=PINECONE_API_KEY)
pinecone_index = pc.Index(PINECONE_INDEX_NAME)
claude_client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)


# Authentication helper
def login_required():
    """Check if user is logged in."""
    return session.get('logged_in', False)


@app.before_request
def check_authentication():
    """Check authentication before each request."""
    # Public routes that don't require login
    public_routes = ['login', 'static']
    
    # Allow access to public routes
    if request.endpoint in public_routes:
        return None
    
    # Check if user is logged in
    if not login_required():
        if request.endpoint and request.endpoint.startswith('api'):
            # API routes return JSON error
            return jsonify({"error": "Authentication required"}), 401
        else:
            # Web routes redirect to login
            return redirect(url_for('login'))
    
    return None


def get_embedding(text: str) -> List[float]:
    """Get embedding from OpenAI API."""
    try:
        response = openai_client.embeddings.create(
            model=EMBEDDING_MODEL,
            input=text
        )
        return response.data[0].embedding
    except Exception as e:
        print(f"Embedding error: {e}")
        return None


def search_pinecone(query: str, top_k: int = TOP_K_RESULTS) -> List[Any]:
    """Search Pinecone for relevant chunks."""
    try:
        # Get query embedding
        query_embedding = get_embedding(query)
        if not query_embedding:
            return []
        
        # Search Pinecone
        results = pinecone_index.query(
            vector=query_embedding,
            top_k=top_k,
            include_metadata=True
        )
        
        return results.matches
    except Exception as e:
        print(f"Pinecone search error: {e}")
        import traceback
        traceback.print_exc()
        return []


def format_context_for_claude(matches: List[Any]) -> str:
    """Format retrieved chunks as context for Claude."""
    if not matches:
        return "No relevant information found in the regulation database."
    
    context = "Here are the relevant sections from EUDR regulations:\n\n"
    
    for i, match in enumerate(matches, 1):
        metadata = match.metadata
        
        context += f"[Source {i}]\n"
        context += f"Regulation: {metadata.get('regulation_number', 'Unknown')}\n"
        context += f"Document: {metadata.get('documentTitle', 'Unknown')}\n"
        context += f"Article: {metadata.get('article', 'Unknown')}"
        
        if metadata.get('paragraph_point'):
            context += f", Paragraph: {metadata.get('paragraph_point')}"
        
        if metadata.get('point'):
            context += f", Point: {metadata.get('point')}"
        
        context += f"\nSection: {metadata.get('section', 'Unknown')}\n"
        
        # Add special metadata if present
        if metadata.get('country'):
            context += f"Country: {metadata.get('country')}\n"
            context += f"Risk Status: {metadata.get('risk_status')}\n"
        
        if metadata.get('geolocation_flag'):
            context += "⚠️ Geolocation-related content\n"
        
        if metadata.get('is_amendment'):
            context += f"⚠️ This amends Regulation (EU) {metadata.get('amends_regulation', 'Unknown')}\n"
        
        context += f"Text: {metadata.get('text', '')}\n\n"
        context += "-" * 60 + "\n\n"
    
    return context


def ask_claude(question: str, context: str) -> str:
    """Ask Claude with retrieved context."""
    system_prompt = """You are an expert assistant for EUDR (EU Deforestation Regulation) regulations. 

Your role:
- Answer questions ONLY based on the provided context from official EU regulations
- Provide precise citations with regulation number, article, and paragraph
- If the answer is not in the context, clearly state "I cannot find this information in the provided regulations"
- Be concise and direct
- Always cite your sources using format: [Regulation (EU) XXXX/XXXX, Article X, Paragraph Y]

IMPORTANT:
- Provide answer in CZECH language first, then ENGLISH language
- Separate the two language versions clearly with a horizontal line

CRITICAL: Do not make up information. Only use what's explicitly stated in the context."""

    try:
        message = claude_client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=2000,
            system=system_prompt,
            messages=[
                {
                    "role": "user",
                    "content": f"Context from regulations:\n\n{context}\n\nQuestion: {question}"
                }
            ]
        )
        
        return message.content[0].text
    except Exception as e:
        return f"❌ Claude API error: {e}"


# Routes

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page."""
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        
        if username == VALID_USERNAME and password == VALID_PASSWORD:
            session['logged_in'] = True
            session['username'] = username
            return redirect(url_for('index'))
        else:
            return render_template('login.html', error="Invalid username or password")
    
    # If already logged in, redirect to index
    if login_required():
        return redirect(url_for('index'))
    
    return render_template('login.html')


@app.route('/logout')
def logout():
    """Logout user."""
    session.clear()
    return redirect(url_for('login'))


@app.route('/')
def index():
    """Render main chat interface."""
    return render_template('index.html')


@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle chat messages."""
    try:
        data = request.get_json()
        question = data.get('question', '').strip()
        
        if not question:
            return jsonify({"error": "Question is required"}), 400
        
        # Search Pinecone
        matches = search_pinecone(question, TOP_K_RESULTS)
        
        if not matches:
            return jsonify({
                "answer": "❌ No relevant information found in the EUDR regulations database.",
                "sources": []
            })
        
        # Format sources for display
        sources = []
        for i, match in enumerate(matches, 1):
            metadata = match.metadata
            source = {
                "index": i,
                "score": round(match.score, 3),
                "regulation": metadata.get('regulation_number', 'N/A'),
                "article": metadata.get('article', 'N/A'),
                "paragraph": metadata.get('paragraph_point', ''),
                "point": metadata.get('point', ''),
                "section": metadata.get('section', 'N/A'),
                "text_preview": metadata.get('text', '')[:200] + "..." if len(metadata.get('text', '')) > 200 else metadata.get('text', '')
            }
            
            # Add special metadata
            if metadata.get('country'):
                source['country'] = metadata.get('country')
                source['risk_status'] = metadata.get('risk_status')
            
            sources.append(source)
        
        # Format context and ask Claude
        context = format_context_for_claude(matches)
        answer = ask_claude(question, context)
        
        # Store in session history
        if 'chat_history' not in session:
            session['chat_history'] = []
        
        session['chat_history'].append({
            "timestamp": datetime.now().isoformat(),
            "question": question,
            "answer": answer,
            "num_sources": len(matches)
        })
        
        return jsonify({
            "answer": answer,
            "sources": sources
        })
        
    except Exception as e:
        print(f"Error in /api/chat: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/api/history', methods=['GET'])
def get_history():
    """Get chat history from session."""
    history = session.get('chat_history', [])
    return jsonify({"history": history})


@app.route('/api/history/clear', methods=['POST'])
def clear_history():
    """Clear chat history."""
    session['chat_history'] = []
    return jsonify({"message": "History cleared"})


@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint."""
    try:
        # Test Pinecone connection
        stats = pinecone_index.describe_index_stats()
        vector_count = stats.get('total_vector_count', 0)
        
        return jsonify({
            "status": "healthy",
            "pinecone_index": PINECONE_INDEX_NAME,
            "vector_count": vector_count,
            "claude_model": CLAUDE_MODEL
        })
    except Exception as e:
        return jsonify({
            "status": "unhealthy",
            "error": str(e)
        }), 500


@app.route('/api/config', methods=['GET'])
def get_config():
    """Get public configuration."""
    return jsonify({
        "claude_model": CLAUDE_MODEL,
        "top_k_results": TOP_K_RESULTS,
        "embedding_model": EMBEDDING_MODEL
    })


if __name__ == '__main__':
    port = int(os.getenv('PORT', 3000))
    app.run(host='0.0.0.0', port=port, debug=False)