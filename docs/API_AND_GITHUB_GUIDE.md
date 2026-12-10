# API, OpenAI & GitHub Setup Guide

## 1. OpenAI API Setup (Server-Side Only)
Never place `OPENAI_API_KEY` in any `VITE_*` variable.
Set it only in server-side `.env` (or Supabase Edge Function secrets):
```env
OPENAI_API_KEY=sk-...
OPENAI_VISION_MODEL=gpt-4o-mini
OPENAI_CHAT_MODEL=gpt-4o-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
```
When `OPENAI_API_KEY` is omitted, FindIt automatically runs in clearly labelled **Demo Mode (Simulated AI)** using deterministic visual/semantic matching so all workflows remain testable offline.

## 2. Configurable Matching Weights
Edit `.env` or adjust live inside **Admin Panel → Matching Weights**:
- `MATCH_WEIGHT_IMAGE=0.25`
- `MATCH_WEIGHT_DESCRIPTION=0.35`
- `MATCH_WEIGHT_CATEGORY=0.15`
- `MATCH_WEIGHT_LOCATION=0.15`
- `MATCH_WEIGHT_TIME=0.10`

## 3. GitHub Version Control Setup
```bash
git init
git add .
git commit -m "feat: initial FindIt AI Lost & Found Platform"
git branch -M main
git remote add origin https://github.com/<your-username>/findit-lost-and-found.git
git push -u origin main
```
Make sure `.env` is never committed (already excluded in `.gitignore`).
