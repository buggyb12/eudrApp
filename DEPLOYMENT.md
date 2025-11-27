# EUDR Chat Assistant - Railway Deployment Guide

## Overview

This guide explains how to deploy the EUDR Chat Assistant Flask web application to Railway.app.

## What's Different from CLI Version?

### Architecture Changes

**CLI Version:**
- Command-line interface
- Local execution only
- Session stored in memory

**Flask Web App:**
- Web-based interface with HTML/CSS/JS
- REST API endpoints
- Deployed on Railway (accessible from anywhere)
- Session stored in Flask sessions (server-side)
- Production-ready with gunicorn

### New Features
- Beautiful responsive UI
- Real-time chat interface
- Source visibility toggle
- Mobile-friendly design
- Health check endpoint
- API for programmatic access

## Prerequisites

1. **Railway Account**
   - Sign up at https://railway.app
   - Free tier available (500 hours/month)

2. **API Keys** (same as before)
   - OpenAI API key
   - Pinecone API key
   - Anthropic API key

3. **Pinecone Index**
   - Must already have ingested EUDR data
   - Note the index name (e.g., `eudr-full`)

## Deployment Steps

### Option 1: Deploy from GitHub (Recommended)

#### 1. Push to GitHub

```bash
# Initialize git repo (if not already)
git init

# Create .gitignore
cat > .gitignore << EOF
.env
__pycache__/
*.pyc
*.pyo
*.pyd
.Python
*.so
*.egg
*.egg-info/
dist/
build/
venv/
ENV/
.vscode/
.idea/
*.swp
*.swo
.DS_Store
*_extracted.txt
eudr_chunks.json
chat_history_*.json
EOF

# Add files
git add app.py Procfile railway.toml requirements.txt
git add templates/ static/
git commit -m "Initial commit: EUDR Flask app"

# Push to GitHub
git remote add origin https://github.com/YOUR_USERNAME/eudr-chat.git
git push -u origin main
```

#### 2. Deploy on Railway

1. Go to https://railway.app
2. Click **"New Project"**
3. Select **"Deploy from GitHub repo"**
4. Authorize Railway to access your GitHub
5. Select your `eudr-chat` repository
6. Railway will automatically detect the app and deploy

#### 3. Set Environment Variables

In Railway dashboard:
1. Click your project
2. Go to **"Variables"** tab
3. Add these variables:

```
OPENAI_API_KEY=sk-...
PINECONE_API_KEY=pcsk_...
ANTHROPIC_API_KEY=sk-ant-...
PINECONE_INDEX_NAME=eudr-full
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
CLAUDE_MODEL=claude-sonnet-4-20250514
TOP_K_RESULTS=5
SECRET_KEY=your-secret-key-min-32-chars-long-random-string
```

**Generate SECRET_KEY:**
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

#### 4. Deploy

- Railway will automatically deploy after you add environment variables
- Wait 2-3 minutes for deployment
- Check **"Deployments"** tab for status

#### 5. Get URL

- Go to **"Settings"** tab
- Click **"Generate Domain"**
- Your app will be available at: `https://your-app-name.up.railway.app`

### Option 2: Deploy via Railway CLI

```bash
# Install Railway CLI
npm i -g @railway/cli

# Login
railway login

# Initialize project
railway init

# Link to project
railway link

# Add environment variables
railway variables set OPENAI_API_KEY="sk-..."
railway variables set PINECONE_API_KEY="pcsk_..."
railway variables set ANTHROPIC_API_KEY="sk-ant-..."
railway variables set PINECONE_INDEX_NAME="eudr-full"
railway variables set SECRET_KEY="your-secret-key"

# Deploy
railway up
```

## File Structure

```
eudr-chat/
├── app.py                 # Flask application
├── requirements.txt       # Python dependencies
├── Procfile              # Railway/Heroku startup
├── railway.toml          # Railway configuration
├── templates/
│   └── index.html        # Chat UI
├── static/
│   ├── style.css         # Styling
│   └── script.js         # Frontend logic
├── .env                  # Local env vars (DO NOT COMMIT)
└── .gitignore           # Git ignore rules
```

## Local Testing

Before deploying, test locally:

```bash
# Install dependencies
pip install -r requirements.txt

# Create .env file
cat > .env << EOF
OPENAI_API_KEY=sk-...
PINECONE_API_KEY=pcsk_...
ANTHROPIC_API_KEY=sk-ant-...
PINECONE_INDEX_NAME=eudr-full
SECRET_KEY=dev-secret-key
EOF

# Run locally
python3 app.py

# Visit: http://localhost:5000
```

## API Endpoints

### Web Interface
- `GET /` - Main chat interface

### API Endpoints
- `POST /api/chat` - Send question, get answer
  ```json
  Request: {"question": "What are EUDR requirements?"}
  Response: {
    "answer": "...",
    "sources": [...]
  }
  ```

- `GET /api/history` - Get chat history
- `POST /api/history/clear` - Clear history
- `GET /api/health` - Health check
- `GET /api/config` - Get configuration

### Example API Usage

```bash
# Health check
curl https://your-app.up.railway.app/api/health

# Ask question
curl -X POST https://your-app.up.railway.app/api/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "What commodities are covered by EUDR?"}'
```

## Troubleshooting

### Deployment Fails

**Check build logs:**
- Railway dashboard → "Deployments" → Click on deployment → View logs

**Common issues:**
1. Missing environment variables
2. Wrong Python version (requires 3.9+)
3. Pinecone index not found
4. API key invalid

**Fix:**
```bash
# Check variables
railway variables

# Redeploy
railway up --detach
```

### App Crashes

**Check runtime logs:**
- Railway dashboard → "Deployments" → "View Logs"

**Common issues:**
1. Pinecone index name wrong
2. API keys expired
3. Port binding issue (use $PORT from env)

### Slow Response

**Increase timeout in Procfile:**
```
web: gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --timeout 180
```

**Add more workers:**
```
--workers 4
```

### Memory Issues

**Railway free tier: 512MB RAM**

If you hit limits:
1. Reduce `TOP_K_RESULTS` in env vars (default: 5)
2. Upgrade Railway plan
3. Reduce worker count

## Monitoring

### Health Check

Visit: `https://your-app.up.railway.app/api/health`

Should return:
```json
{
  "status": "healthy",
  "pinecone_index": "eudr-full",
  "vector_count": 350,
  "claude_model": "claude-sonnet-4-20250514"
}
```

### Logs

```bash
# View logs via CLI
railway logs

# Or in Railway dashboard → "Deployments" → "View Logs"
```

## Cost Estimation

### Railway
- **Free tier**: 500 hours/month, 512MB RAM
- **Pro**: $5/month + usage ($0.000231/GB-hour)

### API Costs (per 1000 queries)
- **OpenAI embeddings**: ~$0.02
- **Pinecone**: ~$0.10 (serverless)
- **Claude API**: ~$3-15 (depends on context size)

**Total**: ~$3-20 per 1000 queries

## Security Best Practices

1. **Never commit .env or API keys to git**
2. **Use strong SECRET_KEY** (32+ random chars)
3. **Enable HTTPS** (Railway does this automatically)
4. **Rate limiting** (add if public-facing):
   ```python
   from flask_limiter import Limiter
   limiter = Limiter(app, default_limits=["100 per hour"])
   ```
5. **Add authentication** if needed:
   ```python
   from flask_httpauth import HTTPBasicAuth
   ```

## Updating the App

```bash
# Make changes
git add .
git commit -m "Update feature X"
git push origin main

# Railway will auto-deploy
```

Or via CLI:
```bash
railway up
```

## Scaling

### Horizontal Scaling
- Railway supports multiple instances
- Use Redis for session storage across instances

### Vertical Scaling
- Upgrade Railway plan for more RAM/CPU

### Performance Tips
1. Enable Pinecone caching
2. Reduce `TOP_K_RESULTS` if responses too slow
3. Use CDN for static assets
4. Add Redis for session management

## Support

**Railway Docs**: https://docs.railway.app
**Flask Docs**: https://flask.palletsprojects.com

**Need help?**
- Railway Discord: https://discord.gg/railway
- Check Railway status: https://railway.statuspage.io

## Next Steps

After deployment:
1. Test the health endpoint
2. Try sample questions
3. Monitor logs for errors
4. Set up custom domain (optional)
5. Add rate limiting for production
6. Consider adding user authentication

## Sample Questions to Test

Once deployed, try these:
- "What commodities are covered by EUDR?"
- "What countries are classified as low risk?"
- "What are the geolocation requirements for due diligence?"
- "When does EUDR come into effect?"
- "What is the difference between Article 3(a) and Article 3(b)?"
