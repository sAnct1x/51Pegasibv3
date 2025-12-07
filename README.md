# 51 Pegasi b - Radial Velocity Analysis with AI Assistant

An interactive Python application for analyzing radial velocity data to detect exoplanets, specifically focusing on **51 Pegasi b** - the first exoplanet discovered around a Sun-like star in 1995. Features **ASTRA**, an AI-powered astronomy assistant!

![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## 🌟 Features

- **Interactive Dashboard**: Clickable graphs with detailed explanations
- **Periodogram Analysis**: Lomb-Scargle frequency analysis for independent period confirmation
- **NASA Validation**: Compares results with official NASA Exoplanet Archive values
- **Modern UI**: Dark theme with intuitive navigation
- **Educational Content**: Comprehensive explanations of the science behind exoplanet detection
- **AI Assistant (ASTRA)**: Ask questions about 51 Pegasi b or general astronomy topics
- **Right-Click Support**: Copy and paste text throughout the application

## 📋 Requirements

- Python 3.8 or higher
- Anthropic API key (for AI assistant - optional but recommended)
- See `requirements.txt` for all dependencies

## 🚀 Installation

1. Clone this repository:
```bash
git clone <your-repo-url>
cd "Project 3 v3"
```

2. Install required dependencies:
```bash
pip install -r requirements.txt
```

3. Set up your API key (optional, for AI assistant):
   - Create a `.env` file in the project directory
   - Add your Anthropic API key:
   ```
   ANTHROPIC_API_KEY=your_api_key_here
   ```
   - Get your API key from: https://console.anthropic.com/
   - **Note**: The `.env` file is already in `.gitignore` to keep your key secure

## 💻 Usage

Run the main script:
```bash
python 51PegasiB1995v3.py
```

The application will:
1. Display a loading screen with progress updates
2. Generate synthetic data if `51peg_rv_data.csv` doesn't exist
3. Perform least-squares optimization to fit orbital parameters
4. Calculate periodogram for independent period verification
5. Display an interactive dashboard with:
   - Phase-folded radial velocity curve
   - Fit residuals
   - Lomb-Scargle periodogram
   - Summary statistics

### Using ASTRA AI Assistant

- Press `~` (tilde) or `` ` `` (backtick) to open/close the AI chat window
- Ask questions about:
  - 51 Pegasi b (distance, discovery, properties, etc.)
  - General astronomy topics
  - The radial velocity analysis results
  - Any space-related questions!

**Note**: The AI assistant requires an Anthropic API key. If no key is provided, the application will run normally but the AI chat will be disabled.

## 📊 What This Does

This application demonstrates the **radial velocity method** for exoplanet detection:

1. **Data Collection**: Measures the star's velocity toward/away from Earth over time
2. **Orbital Fitting**: Fits a Keplerian circular orbit model to the data
3. **Period Detection**: Uses Lomb-Scargle periodogram to independently confirm the orbital period
4. **Mass Calculation**: Derives the minimum planet mass from the velocity amplitude
5. **Validation**: Compares results with NASA's official values

## 🔬 Scientific Background

**51 Pegasi b** was discovered in 1995 by Michel Mayor and Didier Queloz using the radial velocity method. This discovery:
- Was the first confirmed exoplanet around a Sun-like star
- Won the 2019 Nobel Prize in Physics
- Revolutionized our understanding of planetary systems
- Is a "Hot Jupiter" - a gas giant orbiting very close to its star

## 📁 Project Structure

```
Project 3 v3/
├── 51PegasiB1995v3.py      # Main application script
├── 51peg_knowledge.csv      # Knowledge base for AI assistant
├── 51peg_rv_data.csv        # Radial velocity data (auto-generated)
├── requirements.txt         # Python dependencies
├── .gitignore              # Git ignore rules
├── .env                    # Environment variables (not tracked)
└── README.md               # This file
```

## 🔒 Security Notes

- **Never commit your `.env` file** - it contains your API key
- The `.gitignore` file is configured to exclude:
  - `.env` files
  - API keys and credentials
  - Python cache files
  - IDE configuration files

## 🛠️ Technical Details

### Key Libraries
- **NumPy**: Numerical computations
- **SciPy**: Optimization and signal processing
- **Matplotlib**: Data visualization
- **Pandas**: Data handling
- **Tkinter**: GUI framework
- **Anthropic**: AI assistant API

### Model Validation
The application validates results against NASA Exoplanet Archive values:
- Period: 4.230785 days
- Amplitude: 55.94 m/s
- Minimum Mass: 0.46 Jupiter masses

## 📝 License

This project is open source and available under the MIT License.

## 🙏 Acknowledgments

- Data validation against NASA Exoplanet Archive
- Discovery credit: Michel Mayor and Didier Queloz (1995)
- Built for educational purposes in astronomy research

## 🐛 Troubleshooting

**AI Assistant not working?**
- Make sure you have a `.env` file with `ANTHROPIC_API_KEY` set
- Check that you have internet connection
- Verify your API key is valid at https://console.anthropic.com/

**Application won't start?**
- Ensure all dependencies are installed: `pip install -r requirements.txt`
- Check Python version: `python --version` (needs 3.8+)
- Make sure `51peg_knowledge.csv` is in the same directory

**Data file missing?**
- The application will auto-generate `51peg_rv_data.csv` if it doesn't exist
- You can also provide your own CSV with columns: `time`, `rv`, `rv_err`

## 📧 Contact

For questions or issues, please open an issue on GitHub.

---

**Happy exoplanet hunting! 🚀✨**

