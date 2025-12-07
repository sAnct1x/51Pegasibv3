# Quick Setup Guide

## First Time Setup

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set Up API Key (Optional but Recommended)**
   
   Create a `.env` file in this directory:
   ```bash
   # On Windows (PowerShell)
   New-Item .env
   
   # On Mac/Linux
   touch .env
   ```
   
   Add this line to `.env`:
   ```
   ANTHROPIC_API_KEY=your_actual_api_key_here
   ```
   
   Get your API key from: https://console.anthropic.com/
   
   **Important**: The `.env` file is already in `.gitignore` - never commit it!

3. **Run the Application**
   ```bash
   python 51PegasiB1995v3.py
   ```

## Files You Need

- ✅ `51PegasiB1995v3.py` - Main script
- ✅ `51peg_knowledge.csv` - Knowledge base (included in repo)
- ⚠️ `51peg_rv_data.csv` - Will be auto-generated if missing
- ⚠️ `.env` - You need to create this with your API key

## Troubleshooting

**"No module named 'anthropic'"**
- Run: `pip install -r requirements.txt`

**AI Assistant not working**
- Check that `.env` file exists and has `ANTHROPIC_API_KEY=...`
- Make sure there are no extra spaces in the `.env` file
- Verify your API key is valid

**Application crashes on startup**
- Make sure `51peg_knowledge.csv` is in the same directory
- Check Python version: `python --version` (needs 3.8+)

