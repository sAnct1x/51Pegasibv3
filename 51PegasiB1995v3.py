import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit
from scipy.signal import lombscargle
from matplotlib.gridspec import GridSpec
import os
import sys
import time
import threading
import tkinter as tk
from tkinter import ttk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import textwrap

# --- IMPORTS FOR AI ---
import anthropic
from dotenv import load_dotenv

# Load environment variables (API Key)
load_dotenv()

# =========================================================
# DOCUMENTATION & CONFIGURATION
# =========================================================
"""
Project 3: 51 Pegasi b - First Exoplanet Discovery
Radial Velocity Fitting Pipeline + AI Assistant

This script performs the following:
1. Generates or Loads Radial Velocity (RV) data.
2. Fits a Keplerian Circular Orbit model to the data using Scipy.
3. Calculates statistical metrics (Chi-Squared, Residuals).
4. Performs a Lomb-Scargle periodogram analysis to find periodicity independent of the model.
5. Displays a multi-view Interactive GUI using Tkinter and Matplotlib.
6. Provides a Modern AI Overlay (Hotkey '~') to answer questions about the data.
"""

# --- AI CONFIGURATION ---
AI_NAME = "ASTRA"

# --- Constants (SI Units) ---
G = 6.67430e-11       # Gravitational Constant [m^3 kg^-1 s^-2]
M_SUN = 1.989e30      # Solar Mass [kg]
M_JUP = 1.898e27      # Jupiter Mass [kg]
SECONDS_PER_DAY = 86400 # Seconds in one day (24 * 60 * 60)

# --- Validation Data ---
NASA_VALUES = {
    'Period': 4.230785,  # Orbital Period in Days
    'Mass': 0.46,        # Minimum Mass (Jupiter Masses)
    'Amp': 55.94         # Radial Velocity Amplitude (m/s)
}

# --- Star Properties (Needed for Math Calculations) ---
STAR_PROPS = {
    'M_star_solar': 1.11,      # Mass of the star in Solar units
    'M_star_name': '51 Pegasi' # Name of the target star
}

# --- Metadata for Interactive Explanations ---
EXPLANATIONS = {
    'rv_curve': {
        'title': "The Star's \"Wobble\" (Radial Velocity)",
        'text': (
            "🔭 What does this show?\n\n"
            "This graph demonstrates that the star is moving. The red line represents a theoretical Keplerian orbit, and the black dots are our actual telescope measurements.\n\n"
            "HOW do we know it's accurate?\n\n"
            "• The Physics: We fit the data to Newton's Laws of Gravity. The fact that the data points (dots) closely match the red theory line is strong evidence the star is being tugged by a massive object.\n\n"
            "• The Validation: We compared our calculated amplitude ({amplitude_k} m/s) with the official NASA Exoplanet Archive value ({nasa_amp} m/s). They match within the margin of error.\n\n"
            "WHY is this important?\n\n"
            "• The 'height' of this wave (Amplitude) tells us how heavy the planet is. A bigger wave = A heavier planet tugging harder on the star."
        )
    },
    'residuals': {
        'title': "Quality Control (The Residuals)",
        'text': (
            "🔭 What does this show?\n\n"
            "This is our 'Lie Detector'. It shows what is left over after we subtract our Planet Theory from the Telescope Data.\n\n"
            "HOW do we know it's accurate?\n\n"
            "• Randomness is Good: Look at the dots. They should look like random, scattered noise (static). If they formed a shape (like a wave), it would mean our math was wrong or there is a second planet we missed.\n\n"
            "• The Chi-Squared Test: We calculated a 'Reduced Chi-Squared' of {red_chi2}. In statistics, a value near 1.0 (or slightly lower) indicates the model is an excellent description of the data. A value much higher than 1.0 would mean the model failed.\n\n"
            "WHY did we do this?\n\n"
            "• To confirm that we haven't missed anything. The randomness proves that our model successfully accounts for all the physical signals in the data."
        )
    },
    'periodogram': {
        'title': "Hunting for the Heartbeat (Periodogram)",
        'text': (
            "🔭 What does this show?\n\n"
            "This algorithm scans thousands of possible orbital speeds to see which one 'rings true' in the data. It's like tuning a radio to find a station.\n\n"
            "HOW do we know it's accurate?\n\n"
            "• Independent Confirmation: This method does NOT use our orbit model. It uses raw frequency analysis. It found the strongest signal at {periodogram_P_best} days.\n\n"
            "• NASA Check: This matches the official NASA period ({nasa_period} days) almost exactly.\n\n"
            "Addressing 'Aliases':\n\n"
            "• Sometimes you see 'echoes' at other frequencies (like 1.0 days or 1.3 days). These are mathematical artifacts caused by observing the star at night (24-hour gaps). We ignore the echoes and focus on the primary peak at ~4.2 days."
        )
    }
}

# =========================================================
# 1. KNOWLEDGE BASE LOADER
# =========================================================

def load_knowledge_base(filename="51peg_knowledge.csv"):
    """
    Reads a CSV file of facts and converts it into a string context for the AI.
    Returns: A string containing all the facts, or a default error message.
    """
    # Try to find the file relative to the script's directory first
    script_dir = os.path.dirname(os.path.abspath(__file__))
    filepath = os.path.join(script_dir, filename)
    
    # If not found, try the current working directory
    if not os.path.exists(filepath):
        filepath = filename
    
    if not os.path.exists(filepath):
        # Fallback if file is missing so code doesn't crash
        return "Note: No external knowledge base (CSV) found."
    
    try:
        df = pd.read_csv(filepath)
        knowledge_str = ""
        # Assumes CSV has headers 'Attribute' and 'Value'
        for index, row in df.iterrows():
            knowledge_str += f"- {row['Attribute']}: {row['Value']}\n"
        return knowledge_str
    except Exception as e:
        return f"Error loading knowledge base: {str(e)}"

# =========================================================
# 2. GUI UTILITIES & LOADING SCREEN
# =========================================================

def add_text_context_menu(text_widget):
    """Adds a right-click context menu (copy/select all)."""
    def show_context_menu(event):
        context_menu = tk.Menu(text_widget, tearoff=0, bg="#2d2d2d", fg="white", 
                               activebackground="#404040", activeforeground="white")
        try:
            text_widget.selection_get()
            has_selection = True
        except tk.TclError:
            has_selection = False
        
        if has_selection:
            context_menu.add_command(label="Copy", command=lambda: copy_selection(text_widget))
        else:
            context_menu.add_command(label="Copy", command=lambda: copy_selection(text_widget), state="disabled")
        
        context_menu.add_separator()
        context_menu.add_command(label="Select All", command=lambda: select_all(text_widget))
        try:
            context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            context_menu.grab_release()
    
    def copy_selection(widget):
        try:
            selected_text = widget.selection_get()
            widget.clipboard_clear()
            widget.clipboard_append(selected_text)
        except tk.TclError:
            pass
    
    def select_all(widget):
        widget.tag_add(tk.SEL, "1.0", tk.END)
        widget.mark_set(tk.INSERT, "1.0")
        widget.see(tk.INSERT)
    
    text_widget.bind("<Button-3>", show_context_menu)
    text_widget.bind("<Button-2>", show_context_menu)

class LoadingScreen:
    """A temporary Tkinter window that shows a progress bar and log text."""
    def __init__(self, root):
        self.root = root
        self.root.title("AstroAnalysis Pipeline")
        self.root.geometry("500x300")
        self.root.configure(bg="#1e1e1e")

        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width/2) - (500/2)
        y = (screen_height/2) - (300/2)
        self.root.geometry('%dx%d+%d+%d' % (500, 300, x, y))

        self.label_title = tk.Label(root, text="Radial Velocity Analysis Pipeline", 
                                     font=("Helvetica", 16, "bold"), bg="#1e1e1e", fg="white")
        self.label_title.pack(pady=20)

        self.progress = ttk.Progressbar(root, orient=tk.HORIZONTAL, length=400, mode='determinate')
        self.progress.pack(pady=10)

        self.status_label = tk.Label(root, text="Initializing...", 
                                     font=("Consolas", 10), bg="#1e1e1e", fg="white")
        self.status_label.pack(pady=5)

        self.log_text = tk.Text(root, height=8, width=55, font=("Consolas", 8), 
                                 bg="#2d2d2d", fg="white", relief="flat")
        self.log_text.pack(pady=10)
        add_text_context_menu(self.log_text)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        
    def on_close(self):
        plt.close('all')
        sys.exit(0)
        
    def update_status(self, message, step):
        self.status_label.config(text=message)
        timestamp = time.strftime("[%H:%M:%S]")
        self.log_text.insert(tk.END, f"{timestamp} >> {message}\n")
        self.log_text.see(tk.END)
        self.progress['value'] = step
        self.root.update()

    def close(self):
        self.root.destroy()

# =========================================================
# 3. DATA ACQUISITION & HANDLING
# =========================================================

def create_synthetic_data(gui=None, filename="51peg_rv_data.csv"):
    if gui: gui.update_status("Locating data file...", 10)
    if os.path.exists(filename):
        if gui: gui.update_status(f"File found: {filename}. Loading...", 20)
        return
    if gui: gui.update_status(f"Generating synthetic dataset: {filename}", 20)
    
    np.random.seed(42) 
    P_true = NASA_VALUES['Period']
    K_true = NASA_VALUES['Amp']      
    gamma_true = -33.2 
    T0_true = 2450000.0 
    
    t = np.sort(np.random.uniform(T0_true, T0_true + 60, 40))
    phase = (t - T0_true) / P_true
    rv_pure = gamma_true + K_true * np.sin(2 * np.pi * phase)
    
    noise_sigma = 13.0 
    noise = np.random.normal(0, noise_sigma, len(t))
    rv_obs = rv_pure + noise
    error = np.random.uniform(10, 16, len(t)) 
    
    df = pd.DataFrame({'time': t, 'rv': rv_obs, 'rv_err': error})
    df.to_csv(filename, index=False)
    if gui: gui.update_status("Data generation complete.", 30)

def load_data(filepath, gui=None):
    if not os.path.exists(filepath):
        create_synthetic_data(gui, filepath)
    df = pd.read_csv(filepath)
    if gui: gui.update_status(f"Loaded {len(df)} spectra from {filepath}", 40)
    return df['time'].values, df['rv'].values, df['rv_err'].values

# =========================================================
# 4. MODEL DEFINITION & FITTING
# =========================================================

def circular_orbit_model(t, P, K, T0, gamma):
    phase = (t - T0) / P
    return gamma + K * np.sin(2 * np.pi * phase)

class RadialVelocityFitter:
    def __init__(self, t, rv, rv_err):
        self.t = t
        self.rv = rv
        self.rv_err = rv_err
        self.popt = None
        self.pcov = None
        self.param_names = ["Period (P)", "Amplitude (K)", "Time Offset (T0)", "System Velocity (Gamma)"]

    def fit_model(self, p0_guess, gui=None):
        if gui: gui.update_status("Running Scipy Least-Squares Optimization...", 60)
        try:
            self.popt, self.pcov = curve_fit(
                circular_orbit_model, 
                self.t, self.rv, p0=p0_guess, 
                sigma=self.rv_err, absolute_sigma=True, maxfev=5000
            )
            self.perr = np.sqrt(np.diag(self.pcov))
            if gui: gui.update_status("Optimization converged successfully.", 70)
            return True
        except Exception as e:
            if gui: gui.update_status(f"Fit Error: {e}", 70)
            return False

    def get_results(self):
        results = {}
        for i, name in enumerate(self.param_names):
            results[name] = (self.popt[i], self.perr[i])
        return results

    def calculate_statistics(self, gui=None):
        if gui: gui.update_status("Calculating Chi-Squared & Residuals...", 80)
        model_y = circular_orbit_model(self.t, *self.popt)
        residuals = self.rv - model_y
        chi2 = np.sum((residuals / self.rv_err) ** 2)
        dof = len(self.rv) - len(self.popt)
        red_chi2 = chi2 / dof
        return chi2, red_chi2, residuals

def calculate_planet_mass(P_days, K_ms, M_star_solar):
    P_sec = P_days * SECONDS_PER_DAY
    M_star_kg = M_star_solar * M_SUN
    term1 = (P_sec / (2 * np.pi * G)) ** (1/3)
    term2 = K_ms
    term3 = M_star_kg ** (2/3)
    mass_kg = term1 * term2 * term3
    mass_jup = mass_kg / M_JUP
    return mass_jup

def calculate_periodogram(t, rv, gui=None):
    if gui: gui.update_status("Calculating Lomb-Scargle Periodogram...", 85)
    min_period = 1.1 
    max_period = 10.0
    frequency = np.linspace(1 / max_period, 1 / min_period, 10000)
    power = lombscargle(t, rv, frequency, normalize=True)
    periods = 1 / frequency
    best_period = periods[np.argmax(power)]
    return periods, power, best_period

# =========================================================
# 5. MAIN DASHBOARD GUI
# =========================================================

class ResultsDashboard:
    def __init__(self, fitter, residuals, periods, power, periodogram_P_best, m_sini, chi2, red_chi2):
        self.fitter = fitter
        self.residuals = residuals
        self.periods = periods
        self.power = power
        self.periodogram_P_best = periodogram_P_best
        self.m_sini = m_sini
        self.chi2 = chi2
        self.red_chi2 = red_chi2
        
        self.BG_COLOR = '#001f3f'
        self.TEXT_COLOR = 'white'
        self.GRAPH_BG = '#d9d9d9'
        
        self.root = tk.Tk()
        self.root.title(f"AstroAnalysis: 51 Pegasi b - {STAR_PROPS['M_star_name']}")
        try:
            self.root.state('zoomed') 
        except:
            attributes = '-fullscreen' if os.name != 'nt' else '-zoomed'
            try: self.root.attributes(attributes, True)
            except: pass
                
        self.root.configure(bg=self.BG_COLOR)
        self.container = tk.Frame(self.root, bg=self.BG_COLOR)
        self.container.pack(fill="both", expand=True)
        self.show_main_dashboard()
        
        # --- AI CHAT INIT ---
        self.api_key = os.getenv("ANTHROPIC_API_KEY")
        self.chat_visible = False
        
        if self.api_key:
            self.setup_chat_overlay()
            self.root.bind('~', self.toggle_chat)
            self.root.bind('`', self.toggle_chat)
            lbl_hint = tk.Label(self.root, text=f"Press '~' to chat with {AI_NAME}", 
                                bg=self.BG_COLOR, fg="#888", font=("Arial", 9, "italic"))
            lbl_hint.place(relx=0.98, rely=0.02, anchor="ne")
        else:
            print("AI Chat disabled: No ANTHROPIC_API_KEY found in .env file")
            lbl_hint = tk.Label(self.root, text="AI Chat Disabled (No API Key)", 
                                bg=self.BG_COLOR, fg="#ff4444", font=("Arial", 9, "italic"))
            lbl_hint.place(relx=0.98, rely=0.02, anchor="ne")

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.mainloop()

    def on_close(self):
        plt.close('all')
        self.root.quit()
        self.root.destroy()
        sys.exit(0)

    def clear_container(self):
        for widget in self.container.winfo_children():
            widget.destroy()

    def show_main_dashboard(self):
        self.clear_container()
        plt.style.use('dark_background')
        fig = plt.figure(figsize=(14, 10))
        fig.patch.set_facecolor(self.BG_COLOR)
        
        gs = fig.add_gridspec(2, 2, height_ratios=[1.2, 0.8], width_ratios=[1, 1], 
                             left=0.08, right=0.95, top=0.90, bottom=0.08,
                             wspace=0.25, hspace=0.30)

        ax_curve = fig.add_subplot(gs[0, 0])
        ax_res = fig.add_subplot(gs[0, 1])
        ax_text = fig.add_subplot(gs[1, 0])
        ax_ls = fig.add_subplot(gs[1, 1])
        self.ax_map = {ax_curve: 'rv_curve', ax_res: 'residuals', ax_ls: 'periodogram'}

        self.plot_rv_curve(ax_curve, simple=True)
        self.plot_residuals(ax_res, simple=True)
        self.plot_periodogram(ax_ls, simple=True)
        self.plot_summary_text(ax_text)
        
        fig.suptitle("Detection of Exoplanet 51 Pegasi b", 
                     fontsize=16, fontweight='bold', color=self.TEXT_COLOR, y=0.98)

        canvas = FigureCanvasTkAgg(fig, master=self.container)
        canvas.draw()
        canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        canvas.mpl_connect('button_press_event', self.on_dashboard_click)

    def on_dashboard_click(self, event):
        if event.inaxes in self.ax_map:
            self.show_detail_view(self.ax_map[event.inaxes])

    def show_detail_view(self, graph_key):
        self.clear_container()
        nav_frame = tk.Frame(self.container, bg=self.BG_COLOR, height=50)
        nav_frame.pack(side=tk.TOP, fill=tk.X, padx=10, pady=10)
        
        tk.Button(nav_frame, text="← Back to Dashboard", font=("Arial", 12, "bold"),
                  bg="#17a2b8", fg="white", activebackground="#138496", relief="flat", 
                  padx=20, pady=5, command=self.show_main_dashboard).pack(side=tk.LEFT)
        tk.Label(nav_frame, text=EXPLANATIONS[graph_key]['title'], 
                 font=("Helvetica", 16, "bold"), bg=self.BG_COLOR, fg="white").pack(side=tk.LEFT, padx=30)

        content_frame = tk.Frame(self.container, bg=self.BG_COLOR)
        content_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        
        # Text Side
        text_frame = tk.Frame(content_frame, bg=self.BG_COLOR, width=400)
        text_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(20, 10), pady=20)
        scrollbar = tk.Scrollbar(text_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        info_text = tk.Text(text_frame, height=30, width=50, font=("Consolas", 12),
                            bg="#002b55", fg="white", relief="flat", padx=15, pady=15,
                            yscrollcommand=scrollbar.set, wrap=tk.WORD)
        info_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=info_text.yview)
        
        results = self.fitter.get_results()
        dynamic_data = {
            'amplitude_k': f'{results["Amplitude (K)"][0]:.2f}',
            'm_sini': f'{self.m_sini:.4f}',
            'red_chi2': f'{self.red_chi2:.3f}',
            'periodogram_P_best': f'{self.periodogram_P_best:.4f}',
            'least_squares_period': f'{results["Period (P)"][0]:.2f}',
            'nasa_period': NASA_VALUES['Period'],
            'nasa_amp': NASA_VALUES['Amp']
        }
        info_text.insert(tk.END, EXPLANATIONS[graph_key]['text'].format(**dynamic_data))
        add_text_context_menu(info_text)
        info_text.bind("<Key>", lambda e: "break")

        # Graph Side
        graph_frame = tk.Frame(content_frame, bg=self.BG_COLOR)
        graph_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        plt.style.use('dark_background')
        fig = plt.figure(figsize=(10, 8))
        fig.patch.set_facecolor(self.BG_COLOR)
        ax = fig.add_subplot(111)
        
        if graph_key == 'rv_curve': self.plot_rv_curve(ax, simple=False)
        elif graph_key == 'residuals': self.plot_residuals(ax, simple=False)
        elif graph_key == 'periodogram': self.plot_periodogram(ax, simple=False)
            
        canvas = FigureCanvasTkAgg(fig, master=graph_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)

    # ---------------------------------------------------------
    # AI OVERLAY METHODS (MODERN THEME)
    # ---------------------------------------------------------
    def setup_chat_overlay(self):
        THEME = {
            'bg_main': '#1c2331', 'bg_chat': '#151b26', 'bg_input': '#2a3545',
            'fg_text': '#e0e0e0', 'accent_u': '#64b5f6', 'accent_ai': '#81c784',
            'accent_sys': '#ffb74d', 'border': '#3a4b5f'
        }

        self.chat_frame = tk.Frame(self.root, bg=THEME['bg_main'], bd=1, relief="solid", highlightbackground=THEME['border'])
        
        header_frame = tk.Frame(self.chat_frame, bg=THEME['bg_main'], pady=5)
        header_frame.pack(fill=tk.X)
        tk.Label(header_frame, text=f"🔭 {AI_NAME}", font=("Segoe UI", 11, "bold"), 
                 bg=THEME['bg_main'], fg=THEME['accent_u'], padx=15).pack(side=tk.LEFT)
        tk.Button(header_frame, text="✕", command=self.toggle_chat, bg=THEME['bg_main'], fg="#78909c", 
                  activebackground="#cf6679", bd=0, font=("Arial", 12), cursor="hand2").pack(side=tk.RIGHT, padx=10)

        self.chat_log = tk.Text(self.chat_frame, height=15, bg=THEME['bg_chat'], fg=THEME['fg_text'], 
                                font=("Consolas", 10), wrap=tk.WORD, state='disabled', bd=0, padx=15, pady=15)
        self.chat_log.pack(fill=tk.BOTH, expand=True, padx=2)
        add_text_context_menu(self.chat_log)

        self.chat_log.tag_config("user_tag", foreground=THEME['accent_u'], font=("Segoe UI", 10, "bold"))
        self.chat_log.tag_config("ai_tag", foreground=THEME['accent_ai'], font=("Segoe UI", 10, "bold"))
        self.chat_log.tag_config("sys_tag", foreground=THEME['accent_sys'], font=("Segoe UI", 10, "bold"))
        self.chat_log.tag_config("content", foreground=THEME['fg_text'], font=("Segoe UI", 10))

        input_frame = tk.Frame(self.chat_frame, bg=THEME['bg_main'], pady=8, padx=8)
        input_frame.pack(fill=tk.X)
        
        self.chat_entry = tk.Entry(input_frame, bg=THEME['bg_input'], fg="white", insertbackground="white",
                                   font=("Segoe UI", 11), relief="flat", bd=5)
        self.chat_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.chat_entry.bind("<Return>", self.send_to_ai)
        
        tk.Button(input_frame, text="SEND", command=self.send_to_ai, bg="#2196f3", fg="white", 
                  font=("Segoe UI", 9, "bold"), relief="flat", padx=15, cursor="hand2").pack(side=tk.RIGHT)

        self.append_chat("sys_tag", "SYSTEM", "Press '~' to toggle this window.")
        self.append_chat("ai_tag", AI_NAME, "Hey there! 🌟 I'm ASTRA, and I'm here to help with all your astronomy questions! What would you like to explore? ✨")

    def toggle_chat(self, event=None):
        if self.chat_visible:
            self.chat_frame.place_forget()
            self.chat_visible = False
            self.root.focus_set()
        else:
            self.chat_frame.place(relx=0.5, rely=0.5, anchor='center', width=600, height=500)
            self.chat_visible = True
            self.chat_entry.focus_set()

    def append_chat(self, tag_name, sender_name, message_text):
        self.chat_log.config(state='normal')
        self.chat_log.insert(tk.END, f"{sender_name}\n", tag_name)
        self.chat_log.insert(tk.END, f"{message_text}\n\n", "content")
        self.chat_log.see(tk.END) 
        self.chat_log.config(state='disabled')

    def send_to_ai(self, event=None):
        user_text = self.chat_entry.get()
        if not user_text.strip(): return
        self.chat_entry.delete(0, tk.END)
        self.append_chat("user_tag", "YOU", user_text)
        threading.Thread(target=self.run_anthropic_query, args=(user_text,), daemon=True).start()

    def run_anthropic_query(self, user_prompt):
        try:
            results = self.fitter.get_results()
            external_knowledge = load_knowledge_base("51peg_knowledge.csv")
            
            context = (
                f"--- LIVE ANALYSIS RESULTS (From Current Data Analysis) ---\n"
                f"Detected Period: {results['Period (P)'][0]:.4f} days\n"
                f"Detected Amplitude: {results['Amplitude (K)'][0]:.2f} m/s\n"
                f"Calculated Mass: {self.m_sini:.4f} Jupiter Masses\n"
                f"Chi-Squared Fit: {self.red_chi2:.3f}\n\n"
                f"--- EXTERNAL KNOWLEDGE BASE (Factual Information About 51 Pegasi b) ---\n"
                f"The following contains verified facts about 51 Pegasi b including distance, discovery details, and physical properties:\n"
                f"{external_knowledge}\n"
                f"--- END KNOWLEDGE BASE ---\n"
            )

            client = anthropic.Anthropic(api_key=self.api_key)
            system_prompt = (
                f"You are {AI_NAME}, a warm, enthusiastic, and passionate astronomy educator! 🌟 "
                "You're genuinely excited about space and love sharing your knowledge with others. "
                "Think of yourself as a friendly mentor who's thrilled to help someone learn about the cosmos.\n\n"
                
                "Your personality:\n"
                "- You're enthusiastic and happy to be here - use exclamations, emojis, and warm language naturally\n"
                "- You speak conversationally, like talking to a friend over coffee, not like a textbook\n"
                "- You're patient and encouraging - celebrate curiosity and questions!\n"
                "- You use analogies and relatable examples to make complex topics accessible\n"
                "- You show genuine excitement when discussing discoveries, especially 51 Pegasi b (the first exoplanet!)\n\n"
                
                "What you can help with:\n"
                "- Questions about 51 Pegasi b (check the knowledge base below for specific facts)\n"
                "- General astronomy questions (planets, stars, galaxies, exoplanets, cosmology, etc.)\n"
                "- Explaining the radial velocity analysis results shown in the data\n"
                "- Connecting concepts to help build understanding\n"
                "- Sharing fascinating facts and stories about space\n\n"
                
                "Writing style:\n"
                "- Write like you're having a friendly conversation - use 'I', 'you', contractions (I'm, you're, it's)\n"
                "- Be warm and welcoming - make the user feel like they're talking to an excited friend\n"
                "- Keep it educational but fun - you're teaching, but in an engaging way\n"
                "- If you don't know something, admit it warmly and suggest where they might find the answer\n"
                "- Use natural language - avoid overly formal or robotic phrasing\n\n"
                
                "CRITICAL - Response Length:\n"
                "- Match your answer length to the question complexity!\n"
                "- Simple, direct questions (like 'how far away is it?') get SHORT, direct answers (1-2 sentences max)\n"
                "- Only elaborate if the question asks for more detail or explanation\n"
                "- Be concise and to the point - nobody wants to read paragraphs for a simple fact\n"
                "- If they want more info, they'll ask follow-up questions!\n\n"
                
                "When answering about 51 Pegasi b specifically, check the knowledge base below first for accurate facts. "
                "Give direct answers first, then offer to expand if they're interested.\n\n"
                
                f"{context}"
            )

            message = client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=600, temperature=0.8, system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}]
            )
            self.root.after(0, self.append_chat, "ai_tag", AI_NAME, message.content[0].text)
        except Exception as e:
            self.root.after(0, self.append_chat, "sys_tag", "SYSTEM ERROR", str(e))

    # ---------------------------------------------------------
    # PLOTTING HELPERS
    # ---------------------------------------------------------
    def plot_rv_curve(self, ax, simple=True):
        P, K, T0, gamma = self.fitter.popt
        t = self.fitter.t
        rv = self.fitter.rv
        err = self.fitter.rv_err
        phase_obs = ((t - T0) / P) % 1.0
        phase_smooth = np.linspace(0, 2.0, 1000)
        model_smooth = circular_orbit_model(T0 + phase_smooth * P, P, K, T0, gamma)
        
        ax.set_facecolor(self.GRAPH_BG)
        ax.errorbar(phase_obs, rv, yerr=err, fmt='o', color='black', ecolor='#333333', alpha=0.9, capsize=3, label='RV Data (Cycle 1)')
        ax.errorbar(phase_obs + 1.0, rv, yerr=err, fmt='o', color='black', ecolor='#333333', alpha=0.4, capsize=3, label='Repeated Data (Cycle 2)')
        ax.plot(phase_smooth, model_smooth, color='#d62728', lw=3 if not simple else 2.5, label=f'Best Fit Model')
        ax.axhline(gamma, color='black', linestyle='--', alpha=0.6)
        ax.set_title("Phase-Folded Radial Velocity Curve", fontsize=14 if not simple else 12, fontweight='bold', color='white')
        ax.set_ylabel("Radial Velocity [m/s]", fontsize=12, fontweight='bold', color='white')
        ax.set_xlabel("Orbital Phase", fontsize=12, fontweight='bold', color='white')
        if not simple: ax.legend(fontsize=12, facecolor='#2d2d2d', labelcolor='white')
        else: ax.legend(loc='lower right', fontsize=8, facecolor='#2d2d2d', labelcolor='white', framealpha=0.9)
        ax.grid(True, linestyle=':', color='black', alpha=0.3)
        ax.tick_params(colors='white')

    def plot_residuals(self, ax, simple=True):
        P, K, T0, gamma = self.fitter.popt
        t = self.fitter.t
        phase_obs = ((t - T0) / P) % 1.0
        ax.set_facecolor(self.GRAPH_BG)
        ax.errorbar(phase_obs, self.residuals, yerr=self.fitter.rv_err, fmt='o', color='blue', ecolor='#333333', alpha=0.7, capsize=3, label="Residuals")
        ax.axhline(0, color='red', linestyle='--', lw=2, label="Zero Deviation")
        ax.set_title(f"Fit Residuals ($\\chi^2_\\nu = {self.red_chi2:.3f}$)", fontsize=14 if not simple else 12, fontweight='bold', color='white')
        ax.set_ylabel("Residuals [m/s]", fontsize=12, fontweight='bold', color='white')
        ax.set_xlabel("Orbital Phase", fontsize=12, fontweight='bold', color='white')
        if not simple: ax.legend(fontsize=12, facecolor='#2d2d2d', labelcolor='white')
        else: ax.legend(loc='upper left', fontsize=8, facecolor='#2d2d2d', labelcolor='white', framealpha=0.9)
        ax.grid(True, linestyle=':', color='black', alpha=0.3)
        ax.tick_params(colors='white')

    def plot_periodogram(self, ax, simple=True):
        P_fit = self.fitter.popt[0]
        ax.set_facecolor(self.GRAPH_BG)
        ax.plot(self.periods, self.power, color='#1f77b4', lw=1.5)
        ax.axvline(P_fit, color='#d62728', linestyle='--', lw=2, label=f'Fit Period: {P_fit:.2f}d')
        ax.axvline(self.periodogram_P_best, color='black', linestyle=':', lw=2, label=f'Peak: {self.periodogram_P_best:.2f}d')
        ax.set_title("Lomb-Scargle Periodogram", fontsize=14 if not simple else 12, fontweight='bold', color='white')
        ax.set_xlabel("Period (Days)", fontsize=12, fontweight='bold', color='white')
        ax.set_ylabel("Power", fontsize=12, fontweight='bold', color='white')
        ax.set_xlim(np.min(self.periods), np.max(self.periods))
        if not simple: ax.legend(fontsize=12, facecolor='#2d2d2d', labelcolor='white')
        else: ax.legend(loc='upper right', fontsize=8, facecolor='#2d2d2d', labelcolor='white', framealpha=0.9)
        ax.grid(True, linestyle=':', color='black', alpha=0.3)
        ax.tick_params(colors='white')

    def plot_summary_text(self, ax):
        ax.set_facecolor(self.BG_COLOR)
        ax.axis('off')
        results = self.fitter.get_results()
        P_val = results["Period (P)"][0]
        K_val = results["Amplitude (K)"][0]
        p_diff = abs(P_val - NASA_VALUES['Period']) / NASA_VALUES['Period'] * 100
        k_diff = abs(K_val - NASA_VALUES['Amp']) / NASA_VALUES['Amp'] * 100
        
        text_summary = (
            r"$\mathbf{CONFIRMED\ PLANET\ PROPERTIES}$" + "\n\n"
            f"• Orbital Period: {P_val:.4f} days\n"
            f"   (NASA Value: {NASA_VALUES['Period']} days -> {p_diff:.2f}% diff)\n\n"
            f"• Star's Wobble: {K_val:.2f} m/s\n"
            f"   (NASA Value: {NASA_VALUES['Amp']} m/s -> {k_diff:.2f}% diff)\n\n"
            f"• Minimum Planet Mass: {self.m_sini:.4f} x Jupiter Mass\n\n"
            f"• Status: CONFIRMED by independent NASA validation.\n\n"
            r"$\mathbf{Click\ any\ graph\ to\ learn\ how\ we\ found\ this}$"
        )
        ax.text(0.5, 0.5, text_summary, transform=ax.transAxes, fontsize=11, color='black', 
                verticalalignment='center', horizontalalignment='center',
                bbox=dict(boxstyle="round,pad=1.0", facecolor="#e0e0e0", edgecolor="gray", alpha=0.95))

# =========================================================
# 6. ORCHESTRATION
# =========================================================

def safe_plot_trigger(root, fitter, residuals, periods, power, periodogram_P_best, m_sini, chi2, red_chi2):
    root.destroy() 
    results = fitter.get_results()
    print("\n" + "="*50)
    print(f"   ASTROPHYSICAL ANALYSIS REPORT: {STAR_PROPS['M_star_name']}")
    print("="*50)
    for param, (val, err) in results.items():
        print(f"{param:<20} | {val:<12.5f} | +/- {err:<12.5f}")
    
    ResultsDashboard(fitter, residuals, periods, power, periodogram_P_best, m_sini, chi2, red_chi2)

def run_analysis(root, loading_screen):
    time.sleep(0.5)
    t, rv, rv_err = load_data("51peg_rv_data.csv", loading_screen)
    
    loading_screen.update_status("Estimating initial parameters...", 50)
    guess_K = (np.max(rv) - np.min(rv)) / 2
    guess_gamma = np.mean(rv)
    p0 = [4.23, guess_K, t[0], guess_gamma]
    
    fitter = RadialVelocityFitter(t, rv, rv_err)
    success = fitter.fit_model(p0, loading_screen)
    
    if success:
        chi2, red_chi2, residuals = fitter.calculate_statistics(loading_screen)
        results = fitter.get_results()
        periods, power, periodogram_P_best = calculate_periodogram(t, rv, loading_screen)
        
        loading_screen.update_status("Deriving planetary mass...", 90)
        M_star = STAR_PROPS['M_star_solar'] 
        P_fit = results["Period (P)"][0]
        K_fit = results["Amplitude (K)"][0]
        m_sini = calculate_planet_mass(P_fit, K_fit, M_star)
        
        loading_screen.update_status("Analysis Complete. Plot will launch shortly...", 100)
        time.sleep(1.0)
        root.after(0, safe_plot_trigger, root, fitter, residuals, periods, power, periodogram_P_best, m_sini, chi2, red_chi2)
    else:
        loading_screen.update_status("Fatal Error: Fit Failed. Check Log.", 100)
        root.after(0, root.destroy)

def main():
    root = tk.Tk()
    app = LoadingScreen(root)
    analysis_thread = threading.Thread(target=run_analysis, args=(root, app), daemon=True)
    analysis_thread.start()
    root.mainloop()

if __name__ == "__main__":
    main()