import customtkinter as ctk
import threading
import os
import json
import datetime
from scraper_backend import RevenueScraper

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

CONFIG_FILE = "config.local.json"

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Odisha Land Revenue Scraper")
        self.geometry("900x700")

        # Initialize scraper with log callback
        self.scraper = RevenueScraper(log_callback=self.log_message)
        self.stop_event = threading.Event()
        
        self.selected_villages_vars_1 = {}
        self.selected_villages_vars_2 = {}
        self.selected_villages_vars_3 = {}
        
        # Session Paths
        self.session_demand_path = None
        self.session_khatiyan_path = None
        self.session_tenant_path = None

        self.create_layout()
        self.load_config()

    def create_layout(self):
        # --- Branding Strip ---
        self.brand_frame = ctk.CTkFrame(self)
        self.brand_frame.pack(fill="x", padx=10, pady=(10, 0))
        self.lbl_brand = ctk.CTkLabel(
            self.brand_frame,
            text="DESGINED BY SUSHANT",
            font=("Arial", 16, "bold")
        )
        self.lbl_brand.pack(pady=6)

        # --- Top Section: Credentials & Login ---
        self.top_frame = ctk.CTkFrame(self)
        self.top_frame.pack(fill="x", padx=10, pady=(8, 10))

        self.lbl_uid = ctk.CTkLabel(self.top_frame, text="User ID:")
        self.lbl_uid.grid(row=0, column=0, padx=5, pady=5)
        self.entry_uid = ctk.CTkEntry(self.top_frame, width=150)
        self.entry_uid.grid(row=0, column=1, padx=5, pady=5)

        self.lbl_pwd = ctk.CTkLabel(self.top_frame, text="Password:")
        self.lbl_pwd.grid(row=0, column=2, padx=5, pady=5)
        self.entry_pwd = ctk.CTkEntry(self.top_frame, width=150, show="*")
        self.entry_pwd.grid(row=0, column=3, padx=5, pady=5)

        self.chk_save = ctk.CTkCheckBox(self.top_frame, text="Save Creds")
        self.chk_save.grid(row=0, column=4, padx=5, pady=5)

        self.lbl_year = ctk.CTkLabel(self.top_frame, text="F.Y.:")
        self.lbl_year.grid(row=0, column=5, padx=5, pady=5)
        self.entry_year = ctk.CTkEntry(self.top_frame, width=100)
        self.entry_year.insert(0, "2025-26")
        self.entry_year.grid(row=0, column=6, padx=5, pady=5)

        self.btn_login = ctk.CTkButton(self.top_frame, text="Login (Revenue)", command=self.start_login_thread)
        self.btn_login.grid(row=0, column=7, padx=10, pady=5)

        # --- Output Folder Selection ---
        self.lbl_folder = ctk.CTkLabel(self.top_frame, text="Output Folder:")
        self.lbl_folder.grid(row=1, column=0, padx=5, pady=5)
        
        self.entry_folder = ctk.CTkEntry(self.top_frame, width=300)
        self.entry_folder.insert(0, os.getcwd()) # Default to current dir
        self.entry_folder.grid(row=1, column=1, columnspan=3, padx=5, pady=5)
        
        self.btn_browse = ctk.CTkButton(self.top_frame, text="Browse", width=80, command=self.browse_folder)
        self.btn_browse.grid(row=1, column=4, padx=5, pady=5)


        # --- Middle Section: Tabs & Logs ---
        self.mid_frame = ctk.CTkFrame(self)
        self.mid_frame.pack(fill="both", expand=True, padx=10, pady=5)

        # Left: Tabs for Features
        self.tab_view = ctk.CTkTabview(self.mid_frame, width=350)
        self.tab_view.pack(side="left", fill="both", padx=5, pady=5)
        
        self.tab_demand = self.tab_view.add("Demand Checklist")
        self.tab_khatiyan = self.tab_view.add("Unpaid Khatiyan List")
        self.tab_tenant = self.tab_view.add("Tenant List")
        self.tab_reports = self.tab_view.add("Reports") # Tab 4

        self.setup_demand_tab()
        self.setup_khatiyan_tab()
        self.setup_tenant_tab()
        self.setup_reports_tab()

        # Right: Logs
        self.right_col = ctk.CTkFrame(self.mid_frame)
        self.right_col.pack(side="right", fill="both", expand=True, padx=5, pady=5)

        self.lbl_logs = ctk.CTkLabel(self.right_col, text="Live Logs", font=("Arial", 14, "bold"))
        self.lbl_logs.pack(pady=5)

        self.txt_logs = ctk.CTkTextbox(self.right_col, width=400)
        self.txt_logs.pack(fill="both", expand=True, padx=5, pady=5)
        self.txt_logs.configure(state="disabled")

        # --- Bottom Section: Global Actions ---
        self.bot_frame = ctk.CTkFrame(self)
        self.bot_frame.pack(fill="x", padx=10, pady=10)

        self.btn_stop = ctk.CTkButton(self.bot_frame, text="Stop All Operations", command=self.stop_scraping, fg_color="red", state="disabled")
        self.btn_stop.pack(padx=20, pady=10)

    def setup_demand_tab(self):
        self.lbl_villages_1 = ctk.CTkLabel(self.tab_demand, text="Select Villages", font=("Arial", 14, "bold"))
        self.lbl_villages_1.pack(pady=5)

        self.btn_select_all_1 = ctk.CTkButton(self.tab_demand, text="Select All", width=100, command=lambda: self.select_all_villages(self.selected_villages_vars_1))
        self.btn_select_all_1.pack(pady=5)
        
        self.scroll_villages_1 = ctk.CTkScrollableFrame(self.tab_demand, width=300)
        self.scroll_villages_1.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.btn_start_1 = ctk.CTkButton(self.tab_demand, text="Start Scraping (CSV)", command=self.start_scraping_thread, fg_color="green", state="disabled")
        self.btn_start_1.pack(pady=10)

    def setup_khatiyan_tab(self):
        self.btn_fetch_khatiyan = ctk.CTkButton(self.tab_khatiyan, text="Go to Khatiyan & Fetch", command=self.start_khatiyan_fetch_thread)
        self.btn_fetch_khatiyan.pack(pady=5)

        self.lbl_villages_2 = ctk.CTkLabel(self.tab_khatiyan, text="Select Villages", font=("Arial", 14, "bold"))
        self.lbl_villages_2.pack(pady=5)

        self.btn_select_all_2 = ctk.CTkButton(self.tab_khatiyan, text="Select All", width=100, command=lambda: self.select_all_villages(self.selected_villages_vars_2))
        self.btn_select_all_2.pack(pady=5)
        
        self.scroll_villages_2 = ctk.CTkScrollableFrame(self.tab_khatiyan, width=300)
        self.scroll_villages_2.pack(fill="both", expand=True, padx=5, pady=5)

        self.btn_start_2 = ctk.CTkButton(self.tab_khatiyan, text="Start Download (Excel)", command=self.start_download_thread, fg_color="blue", state="disabled")
        self.btn_start_2.pack(pady=10)

    def setup_tenant_tab(self):
        self.btn_login_bhulekh = ctk.CTkButton(self.tab_tenant, text="Login to Bhulekh", command=self.start_bhulekh_login_thread, fg_color="orange")
        self.btn_login_bhulekh.pack(pady=5)

        self.lbl_villages_3 = ctk.CTkLabel(self.tab_tenant, text="Select Villages", font=("Arial", 14, "bold"))
        self.lbl_villages_3.pack(pady=5)

        self.btn_select_all_3 = ctk.CTkButton(self.tab_tenant, text="Select All", width=100, command=lambda: self.select_all_villages(self.selected_villages_vars_3))
        self.btn_select_all_3.pack(pady=5)
        
        self.scroll_villages_3 = ctk.CTkScrollableFrame(self.tab_tenant, width=300)
        self.scroll_villages_3.pack(fill="both", expand=True, padx=5, pady=5)

        self.btn_start_3 = ctk.CTkButton(self.tab_tenant, text="Start Scraping (CSV)", command=self.start_tenant_download_thread, fg_color="blue", state="disabled")
        self.btn_start_3.pack(pady=10)

    # ... (log_message, browse_folder, save_config, load_config, create_session_folders, start_login_thread, run_login, start_bhulekh_login_thread, run_bhulekh_login, start_khatiyan_fetch_thread, run_khatiyan_fetch, update_village_list, select_all_villages, start_scraping_thread, run_scraping, start_download_thread, run_download)

    def start_tenant_download_thread(self):
        self.stop_event.clear()
        self.btn_start_3.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        threading.Thread(target=self.run_tenant_download).start()

    def run_tenant_download(self):
        selected = [v for v, var in self.selected_villages_vars_3.items() if var.get()]
        if not selected:
            self.log_message("No villages selected!")
            self.btn_start_3.configure(state="normal")
            self.btn_stop.configure(state="disabled")
            return

        if not self.session_tenant_path:
            self.log_message("Error: Session folder not initialized. Please login again.")
            return
        
        self.log_message(f"Starting Tenant List Scraping (CSV) for {len(selected)} villages...")
        self.log_message(f"Saving to: {self.session_tenant_path}")
        self.scraper.scrape_tenant_villages(selected, self.session_tenant_path, self.stop_event)
        
        self.log_message("Scraping completed.")
        self.btn_start_3.configure(state="normal")
        self.btn_stop.configure(state="disabled")

    def log_message(self, msg):
        self.txt_logs.configure(state="normal")
        self.txt_logs.insert("end", msg + "\n")
        self.txt_logs.see("end")
        self.txt_logs.configure(state="disabled")

    def browse_folder(self):
        folder = ctk.filedialog.askdirectory()
        if folder:
            self.entry_folder.delete(0, "end")
            self.entry_folder.insert(0, folder)

    def save_config(self):
        if self.chk_save.get():
            data = {
                "uid": self.entry_uid.get(),
                "pwd": self.entry_pwd.get(),
                "year": self.entry_year.get(),
                "folder": self.entry_folder.get()
            }
            with open(CONFIG_FILE, "w") as f:
                json.dump(data, f)

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r") as f:
                    data = json.load(f)
                    self.entry_uid.insert(0, data.get("uid", ""))
                    self.entry_pwd.insert(0, data.get("pwd", ""))
                    if data.get("year"):
                        self.entry_year.delete(0, "end")
                        self.entry_year.insert(0, data.get("year"))
                    if data.get("folder"):
                        self.entry_folder.delete(0, "end")
                        self.entry_folder.insert(0, data.get("folder"))
                    self.chk_save.select()
            except:
                pass

    def create_session_folders(self):
        # Helper to create folders if they don't exist (idempotent)
        base_folder = self.entry_folder.get() or os.getcwd()
        # If session folder doesn't exist, create one. 
        # But we want to REUSE if it exists? 
        # The prompt said "once user login a session folder should be created". 
        # If we login to Bhulekh separately, should we use the SAME folder?
        # Yes, "inside session folder".
        # If self.session_demand_path is None, it means we haven't logged into Revenue yet.
        # We should create a new session folder if one doesn't exist.
        
        if not self.session_demand_path:
            timestamp = datetime.datetime.now().strftime("%d-%m-%Y %H-%M-%S")
            session_folder = os.path.join(base_folder, f"Arrear {timestamp}")
            self.session_demand_path = os.path.join(session_folder, "demand")
            self.session_khatiyan_path = os.path.join(session_folder, "unpaid khatiyan")
            self.session_tenant_path = os.path.join(session_folder, "tenant details")
            self.log_message(f"Session initialized: {session_folder}")
        
        os.makedirs(self.session_demand_path, exist_ok=True)
        os.makedirs(self.session_khatiyan_path, exist_ok=True)
        os.makedirs(self.session_tenant_path, exist_ok=True)

    def start_login_thread(self):
        self.save_config()
        self.btn_login.configure(state="disabled")
        threading.Thread(target=self.run_login).start()

    def run_login(self):
        uid = self.entry_uid.get()
        pwd = self.entry_pwd.get()
        year = self.entry_year.get()

        self.scraper.login(uid, pwd)
        
        if self.scraper.wait_for_login_success():
            self.create_session_folders()

            if self.scraper.navigate_to_demand_page():
                villages = self.scraper.get_villages(year)
                self.update_village_list(villages, self.scroll_villages_1, self.selected_villages_vars_1)
                self.btn_start_1.configure(state="normal")
                self.btn_fetch_khatiyan.configure(state="normal") 
            else:
                self.log_message("Failed to navigate to demand page.")
        else:
            self.log_message("Login failed or timed out.")
        
        self.btn_login.configure(state="normal")

    def start_bhulekh_login_thread(self):
        self.save_config()
        self.btn_login_bhulekh.configure(state="disabled")
        threading.Thread(target=self.run_bhulekh_login).start()

    def run_bhulekh_login(self):
        uid = self.entry_uid.get()
        pwd = self.entry_pwd.get()
        
        self.scraper.login_bhulekh(uid, pwd)
        
        # Wait for user to solve captcha and login
        # We can reuse wait_for_login_success if the success indicator is similar, 
        # or just wait for the user to click a "I have logged in" button?
        # Or we can check for the "Village Tenant Details" link presence loop.
        
        self.log_message("Waiting for Bhulekh Login...")
        # Simple wait loop for the sidebar link
        success = False
        for _ in range(60): # Wait 2 mins
            try:
                if self.scraper.driver.find_elements("xpath", '//*[@id="sidebar"]/ul/li[9]/a/span'):
                    success = True
                    break
            except:
                pass
            import time
            time.sleep(2)
            
        if success:
            self.log_message("Bhulekh Login Detected!")
            self.create_session_folders()
            
            if self.scraper.navigate_to_tenant_details():
                villages = self.scraper.get_bhulekh_villages()
                self.update_village_list(villages, self.scroll_villages_3, self.selected_villages_vars_3)
                self.btn_start_3.configure(state="normal")
            else:
                self.log_message("Failed to navigate to Tenant Details.")
        else:
            self.log_message("Bhulekh Login timed out. Please try again.")

        self.btn_login_bhulekh.configure(state="normal")

    def start_khatiyan_fetch_thread(self):
        self.btn_fetch_khatiyan.configure(state="disabled")
        threading.Thread(target=self.run_khatiyan_fetch).start()

    def run_khatiyan_fetch(self):
        year = self.entry_year.get()
        if self.scraper.navigate_to_unpaid_khatiyan():
            villages = self.scraper.get_villages(year)
            self.update_village_list(villages, self.scroll_villages_2, self.selected_villages_vars_2)
            self.btn_start_2.configure(state="normal")
        else:
            self.log_message("Failed to navigate to Unpaid Khatiyan page.")
        self.btn_fetch_khatiyan.configure(state="normal")

    def update_village_list(self, villages, scroll_frame, var_dict):
        # Clear existing
        for widget in scroll_frame.winfo_children():
            widget.destroy()
        var_dict.clear()

        for v in villages:
            var = ctk.BooleanVar()
            chk = ctk.CTkCheckBox(scroll_frame, text=v, variable=var)
            chk.pack(anchor="w", padx=5, pady=2)
            var_dict[v] = var

    def select_all_villages(self, var_dict):
        for var in var_dict.values():
            var.set(True)

    def start_scraping_thread(self):
        self.stop_event.clear()
        self.btn_start_1.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        threading.Thread(target=self.run_scraping).start()

    def run_scraping(self):
        selected = [v for v, var in self.selected_villages_vars_1.items() if var.get()]
        if not selected:
            self.log_message("No villages selected!")
            self.btn_start_1.configure(state="normal")
            self.btn_stop.configure(state="disabled")
            return

        if not self.session_demand_path:
            self.log_message("Error: Session folder not initialized. Please login again.")
            return

        self.log_message(f"Starting CSV Scrape for {len(selected)} villages...")
        self.log_message(f"Saving to: {self.session_demand_path}")
        self.scraper.scrape_villages(selected, self.session_demand_path, self.stop_event)
        
        self.log_message("Scraping completed.")
        self.btn_start_1.configure(state="normal")
        self.btn_stop.configure(state="disabled")

    def start_download_thread(self):
        self.stop_event.clear()
        self.btn_start_2.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        threading.Thread(target=self.run_download).start()

    def run_download(self):
        selected = [v for v, var in self.selected_villages_vars_2.items() if var.get()]
        if not selected:
            self.log_message("No villages selected!")
            self.btn_start_2.configure(state="normal")
            self.btn_stop.configure(state="disabled")
            return

        if not self.session_khatiyan_path:
            self.log_message("Error: Session folder not initialized. Please login again.")
            return

        year = self.entry_year.get()
        
        self.log_message(f"Starting Excel Download for {len(selected)} villages...")
        self.log_message(f"Saving to: {self.session_khatiyan_path}")
        self.scraper.download_khatiyan_villages(selected, self.session_khatiyan_path, year, self.stop_event)
        
        self.log_message("Download completed.")
        self.btn_start_2.configure(state="normal")
        self.btn_stop.configure(state="disabled")

    def start_tenant_download_thread(self):
        self.stop_event.clear()
        self.btn_start_3.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        threading.Thread(target=self.run_tenant_download).start()

    def run_tenant_download(self):
        selected = [v for v, var in self.selected_villages_vars_3.items() if var.get()]
        if not selected:
            self.log_message("No villages selected!")
            self.btn_start_3.configure(state="normal")
            self.btn_stop.configure(state="disabled")
            return

        if not self.session_tenant_path:
            self.log_message("Error: Session folder not initialized. Please login again.")
            return
        
        self.log_message(f"Starting Tenant List Scraping (CSV) for {len(selected)} villages...")
        self.log_message(f"Saving to: {self.session_tenant_path}")
        self.scraper.scrape_tenant_villages(selected, self.session_tenant_path, self.stop_event)
        
        self.log_message("Scraping completed.")
        self.btn_start_3.configure(state="normal")
        self.btn_stop.configure(state="disabled")

    def setup_reports_tab(self):
        self.lbl_reports = ctk.CTkLabel(self.tab_reports, text="Generate Final Reports", font=("Arial", 14, "bold"))
        self.lbl_reports.pack(pady=10)
        
        # Manual Folder Selection Frame
        self.frame_manual = ctk.CTkFrame(self.tab_reports)
        self.frame_manual.pack(pady=10, padx=10, fill="x")
        
        ctk.CTkLabel(self.frame_manual, text="Manual Folder Selection (Optional)", font=("Arial", 12, "bold")).pack(pady=5)
        
        # Unpaid Khatiyan
        self.frame_unpaid = ctk.CTkFrame(self.frame_manual, fg_color="transparent")
        self.frame_unpaid.pack(fill="x", pady=2)
        ctk.CTkLabel(self.frame_unpaid, text="Unpaid Khatiyan:", width=100).pack(side="left", padx=5)
        self.entry_unpaid = ctk.CTkEntry(self.frame_unpaid)
        self.entry_unpaid.pack(side="left", fill="x", expand=True, padx=5)
        ctk.CTkButton(self.frame_unpaid, text="Browse", width=60, command=lambda: self.browse_folder_manual(self.entry_unpaid)).pack(side="right", padx=5)
        
        # Tenant Details
        self.frame_tenant = ctk.CTkFrame(self.frame_manual, fg_color="transparent")
        self.frame_tenant.pack(fill="x", pady=2)
        ctk.CTkLabel(self.frame_tenant, text="Tenant Details:", width=100).pack(side="left", padx=5)
        self.entry_tenant = ctk.CTkEntry(self.frame_tenant)
        self.entry_tenant.pack(side="left", fill="x", expand=True, padx=5)
        ctk.CTkButton(self.frame_tenant, text="Browse", width=60, command=lambda: self.browse_folder_manual(self.entry_tenant)).pack(side="right", padx=5)
        
        # Demand
        self.frame_demand = ctk.CTkFrame(self.frame_manual, fg_color="transparent")
        self.frame_demand.pack(fill="x", pady=2)
        ctk.CTkLabel(self.frame_demand, text="Demand Data:", width=100).pack(side="left", padx=5)
        self.entry_demand = ctk.CTkEntry(self.frame_demand)
        self.entry_demand.pack(side="left", fill="x", expand=True, padx=5)
        ctk.CTkButton(self.frame_demand, text="Browse", width=60, command=lambda: self.browse_folder_manual(self.entry_demand)).pack(side="right", padx=5)

        self.btn_generate_reports = ctk.CTkButton(self.tab_reports, text="Generate Reports", command=self.start_report_thread)
        self.btn_generate_reports.pack(pady=20)
        
        self.lbl_report_status = ctk.CTkLabel(self.tab_reports, text="")
        self.lbl_report_status.pack(pady=5)

    def browse_folder_manual(self, entry_widget):
        folder = ctk.filedialog.askdirectory()
        if folder:
            entry_widget.delete(0, "end")
            entry_widget.insert(0, folder)

    def start_report_thread(self):
        self.stop_event.clear()
        self.report_thread = threading.Thread(target=self.run_report_generation)
        self.report_thread.start()
        
        self.lbl_report_status.configure(text="Generating Reports...")
        self.btn_generate_reports.configure(state="disabled")
        # self.check_thread_status(self.report_thread, self.lbl_report_status, self.btn_generate_reports) # check_thread_status not defined, removing

    def run_report_generation(self):
        # Check for manual paths first
        unpaid_path = self.entry_unpaid.get().strip()
        tenant_path = self.entry_tenant.get().strip()
        demand_path = self.entry_demand.get().strip()
        
        session_folder = None
        
        if not unpaid_path:
            # Fallback to session folder logic if no manual path provided
            if self.session_demand_path:
                session_folder = os.path.dirname(self.session_demand_path)
            else:
                # Try to find latest
                base_dir = os.getcwd()
                folders = glob.glob(os.path.join(base_dir, "Arrear *"))
                if folders:
                    session_folder = max(folders, key=os.path.getctime)
        
        self.scraper.generate_reports(session_folder, self.stop_event, unpaid_path, tenant_path, demand_path)
        
        self.lbl_report_status.configure(text="Report Generation Finished.")
        self.btn_generate_reports.configure(state="normal")

    def stop_scraping(self):
        self.stop_event.set()
        self.log_message("Stopping...")

if __name__ == "__main__":
    app = App()
    app.mainloop()
