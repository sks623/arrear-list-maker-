import os
import time
import pandas as pd
import glob
import re
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

class RevenueScraper:
    def __init__(self, log_callback=None):
        self.log_callback = log_callback
        self.driver = None

    def log(self, message):
        print(message)
        if self.log_callback:
            self.log_callback(str(message))

    def launch_browser(self):
        self.log("Initializing browser...")
        try:
            options = webdriver.ChromeOptions()
            options.add_argument('--disable-gpu')

            # Install ChromeDriver and find the actual .exe
            driver_path = ChromeDriverManager().install()
            # webdriver-manager sometimes returns wrong file; find chromedriver.exe in same dir
            driver_dir = os.path.dirname(driver_path)
            chromedriver_exe = os.path.join(driver_dir, "chromedriver.exe")
            if not os.path.exists(chromedriver_exe):
                # Search parent directory
                parent_dir = os.path.dirname(driver_dir)
                for root, dirs, files in os.walk(parent_dir):
                    if "chromedriver.exe" in files:
                        chromedriver_exe = os.path.join(root, "chromedriver.exe")
                        break

            self.log(f"Using ChromeDriver: {chromedriver_exe}")
            self.driver = webdriver.Chrome(service=Service(chromedriver_exe), options=options)
            self.driver.maximize_window()
            self.log("Browser initialized successfully")
        except Exception as e:
            self.log(f"Browser init failed: {e}")
            raise RuntimeError(
                "Chrome/ChromeDriver not found. Please install Google Chrome "
                "and check your internet connection."
            )

    def login(self, user_id, password):
        if not self.driver:
            self.launch_browser()
        
        self.log("Navigating to login page...")
        try:
            self.driver.get("https://odishalandrevenue.nic.in/DefaultLogin.aspx")
            
            # Auto-fill credentials if provided
            if user_id:
                self.log(f"Entering User ID: {user_id}")
                user_field = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, '//*[@id="ctl00_ContentPlaceHolder1_txtUserId"]'))
                )
                user_field.clear()
                user_field.send_keys(user_id)
            
            if password:
                self.log("Entering Password...")
                pass_field = self.driver.find_element(By.XPATH, '//*[@id="ctl00_ContentPlaceHolder1_txtPassword"]')
                pass_field.clear()
                pass_field.send_keys(password)
            
            self.log("Please enter Captcha and click Login in the browser.")
            
        except Exception as e:
            self.log(f"Error during login navigation: {e}")

    def wait_for_login_success(self):
        self.log("Waiting for successful login (checking for dashboard)...")
        try:
            # Wait until we are redirected or see a specific element of the dashboard
            # Adjust the condition based on the actual dashboard page
            WebDriverWait(self.driver, 300).until(
                lambda d: "DefaultLogin" not in d.current_url and "DepartmentUserLogin" not in d.current_url
            )
            self.log("Login detected!")
            return True
        except Exception as e:
            self.log(f"Login wait timed out or failed: {e}")
            return False

    def navigate_to_demand_page(self):
        self.log("Navigating to Demand Check List page...")
        try:
            # Try clicking the link
            try:
                demand_link = WebDriverWait(self.driver, 5).until(
                    EC.element_to_be_clickable((By.PARTIAL_LINK_TEXT, "Demand Check-list"))
                )
                demand_link.click()
            except:
                self.log("Link not found, trying direct URL...")
                self.driver.get("https://odishalandrevenue.nic.in/Content/ReortRtrent.aspx") # Verify this URL
            
            # Verify we are on the page
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "ctl00_ContentPlaceHolder1_ddlFinalYr"))
            )
            self.log("Arrived at Demand Check List page.")
            return True
        except Exception as e:
            self.log(f"Error navigating to demand page: {e}")
            return False

    def get_villages(self, year):
        self.log(f"Selecting Year {year}...")
        try:
            year_dropdown = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "ctl00_ContentPlaceHolder1_ddlFinalYr"))
            )
            select_year = Select(year_dropdown)
            select_year.select_by_visible_text(year)
            time.sleep(2) # Wait for postback

            self.log("Fetching village list...")
            village_dropdown = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "ctl00_ContentPlaceHolder1_ddlvillage"))
            )
            select_village = Select(village_dropdown)
            villages = [opt.text for opt in select_village.options if opt.text != "--Select--"]
            self.log(f"Found {len(villages)} villages.")
            return villages
        except Exception as e:
            self.log(f"Error fetching villages: {e}")
            return []

    def scrape_villages(self, villages, output_folder, stop_event=None):
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)
            self.log(f"Created output folder: {output_folder}")

        for village in villages:
            if stop_event and stop_event.is_set():
                self.log("Scraping stopped by user.")
                break

            self.log(f"Processing village: {village}")
            file_path = os.path.join(output_folder, f"{village}.csv")
            
            if os.path.exists(file_path):
                self.log(f"  Skipping {village} (already exists)")
                continue

            try:
                # Re-find dropdown
                village_dropdown = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.ID, "ctl00_ContentPlaceHolder1_ddlvillage"))
                )
                select_village = Select(village_dropdown)
                select_village.select_by_visible_text(village)
                
                time.sleep(2)

                # Click View
                try:
                    view_btn = WebDriverWait(self.driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, '//*[@id="ctl00_ContentPlaceHolder1_btnView" or @id="ctl00_ContentPlaceHolder1_btnview"]'))
                    )
                    view_btn.click()
                except:
                    self.log("  Standard click failed, trying JS click...")
                    view_btn = self.driver.find_element(By.XPATH, '//*[@id="ctl00_ContentPlaceHolder1_btnView" or @id="ctl00_ContentPlaceHolder1_btnview"]')
                    self.driver.execute_script("arguments[0].click();", view_btn)
                
                # Wait for table
                self.log("  Waiting for data...")
                WebDriverWait(self.driver, 20).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "#orderprint table"))
                )
                
                # Extract
                table_element = self.driver.find_element(By.CSS_SELECTOR, "#orderprint table")
                table_html = table_element.get_attribute('outerHTML')
                
                dfs = pd.read_html(table_html)
                if dfs:
                    df = dfs[0]
                    df.to_csv(file_path, index=False, encoding='utf-8-sig')
                    self.log(f"  Saved {len(df)} rows to {village}.csv")
                else:
                    self.log("  No data found in table.")

            except Exception as e:
                self.log(f"  Error scraping {village}: {e}")
            
            time.sleep(1)

    def navigate_to_unpaid_khatiyan(self):
        self.log("Navigating to Unpaid Khatiyan List page...")
        try:
            # Click the link using the provided full XPath
            link = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, "/html/body/form/div[3]/div[4]/div[1]/div/ul/li[8]/a"))
            )
            link.click()
            
            # Verify we are on the page (check for FY dropdown)
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "ctl00_ContentPlaceHolder1_ddlFinalYr"))
            )
            self.log("Arrived at Unpaid Khatiyan List page.")
            return True
        except Exception as e:
            self.log(f"Error navigating to Unpaid Khatiyan page: {e}")
            return False

    def download_khatiyan_villages(self, villages, output_folder, year, stop_event=None):
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)
            self.log(f"Created output folder: {output_folder}")

        # Enable Download in Headless/Normal mode to specific folder
        self.driver.execute_cdp_cmd("Page.setDownloadBehavior", {
            "behavior": "allow",
            "downloadPath": output_folder
        })

        for village in villages:
            if stop_event and stop_event.is_set():
                self.log("Downloading stopped by user.")
                break

            self.log(f"Processing village: {village}")
            
            # Check if file already exists (renamed)
            final_path = os.path.join(output_folder, f"{village}.xls") # Assuming .xls, check actual ext later
            if os.path.exists(final_path):
                self.log(f"  Skipping {village} (already exists)")
                continue

            try:
                # Select Year
                year_dropdown = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, '//*[@id="ctl00_ContentPlaceHolder1_ddlFinalYr"]'))
                )
                select_year = Select(year_dropdown)
                select_year.select_by_visible_text(year)
                time.sleep(2)

                # Select Village
                # User provided ID: ctl00_ContentPlaceHolder1_ddlvillage (in first comment)
                village_dropdown = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, '//*[@id="ctl00_ContentPlaceHolder1_ddlvillage"]'))
                )
                select_village = Select(village_dropdown)
                select_village.select_by_visible_text(village)
                
                time.sleep(2)

                # Click View First (User Request)
                try:
                    view_btn = WebDriverWait(self.driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, '//*[@id="ctl00_ContentPlaceHolder1_btnview"]'))
                    )
                    view_btn.click()
                    self.log("  Clicked View, waiting for result...")
                    time.sleep(3) # Wait for table/button to load
                except Exception as e:
                    self.log(f"  Could not click View button: {e}")
                    continue

                # Snapshot folder contents before download
                before_files = set(os.listdir(output_folder))

                # Click Download (Print)
                # User provided XPath: //*[@id="ctl00_ContentPlaceHolder1_btnprint"]
                try:
                    download_btn = WebDriverWait(self.driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, '//*[@id="ctl00_ContentPlaceHolder1_btnprint"]'))
                    )
                    download_btn.click()
                    self.log("  Clicked Download...")
                except:
                    self.log("  No data found (Download button not visible). Skipping.")
                    continue
                
                # Wait for file download using snapshot diff
                self.log("  Waiting for download to complete...")
                downloaded_file = self.wait_for_new_file(output_folder, before_files)
                
                if downloaded_file:
                    # Rename file
                    ext = os.path.splitext(downloaded_file)[1]
                    new_path = os.path.join(output_folder, f"{village}{ext}")
                    
                    # Remove existing if any
                    if os.path.exists(new_path):
                        os.remove(new_path)
                        
                    os.rename(os.path.join(output_folder, downloaded_file), new_path)
                    self.log(f"  Downloaded and renamed to {village}{ext}")
                else:
                    self.log("  Download timed out or failed.")

            except Exception as e:
                self.log(f"  Error processing {village}: {e}")
            
            time.sleep(1)

    def wait_for_new_file(self, folder, existing_files, timeout=60):
        # Wait for a new file to appear in the folder that is NOT in existing_files
        start_time = time.time()
        while time.time() - start_time < timeout:
            current_files = set(os.listdir(folder))
            new_files = current_files - existing_files
            
            # Filter out temp files
            valid_new_files = [f for f in new_files if not f.endswith('.crdownload') and not f.endswith('.tmp')]
            
            if valid_new_files:
                filename = valid_new_files[0]
                filepath = os.path.join(folder, filename)
                
                # Check 1: Ensure .crdownload is gone
                if f"{filename}.crdownload" in current_files:
                    time.sleep(1)
                    continue
                
                # Check 2: File Size Stability
                try:
                    initial_size = os.path.getsize(filepath)
                    if initial_size == 0:
                        time.sleep(1)
                        continue

                    time.sleep(1)
                    final_size = os.path.getsize(filepath)
                    
                    if initial_size == final_size:
                        return filename
                except OSError:
                    pass
            
            time.sleep(1)
        return None
    def login_bhulekh(self, uid, pwd):
        self.launch_browser()
        self.log("Navigating to Bhulekh Login...")
        self.driver.get("https://bhulekh.ori.nic.in/RILogin.aspx")
        
        try:
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.XPATH, '//*[@id="txtUserId"]'))
            )
            
            self.driver.find_element(By.XPATH, '//*[@id="txtUserId"]').send_keys(uid)
            self.driver.find_element(By.XPATH, '//*[@id="txtPassword"]').send_keys(pwd)
            
            self.log("Credentials entered. Please solve Captcha and Login manually.")
            return True
        except Exception as e:
            self.log(f"Error during Bhulekh login init: {e}")
            return False

    def navigate_to_tenant_details(self):
        self.log("Navigating to Village Tenant Details...")
        try:
            # Click "Village Tenant Details"
            link = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, '//*[@id="sidebar"]/ul/li[9]/a/span'))
            )
            link.click()
            
            # Verify we are on the page (check for Village dropdown)
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.XPATH, '/html/body/form/div[3]/div/div/div/div[2]/div/div/div/div/div[1]/div/div/div/select'))
            )
            self.log("Arrived at Tenant Details page.")
            return True
        except Exception as e:
            self.log(f"Error navigating to Tenant Details: {e}")
            return False

    def get_bhulekh_villages(self):
        try:
            dropdown = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.XPATH, '/html/body/form/div[3]/div/div/div/div[2]/div/div/div/div/div[1]/div/div/div/select'))
            )
            select = Select(dropdown)
            villages = [option.text for option in select.options if option.text != "--Select--"]
            self.log(f"Found {len(villages)} villages.")
            return villages
        except Exception as e:
            self.log(f"Error fetching villages: {e}")
            return []

    def scrape_tenant_villages(self, villages, output_folder, stop_event=None):
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)
            self.log(f"Created output folder: {output_folder}")

        for village in villages:
            if stop_event and stop_event.is_set():
                self.log("Scraping stopped by user.")
                break

            self.log(f"Processing village: {village}")
            
            # Check if file already exists
            file_path = os.path.join(output_folder, f"{village}.csv")
            if os.path.exists(file_path):
                self.log(f"  Skipping {village} (already exists)")
                continue

            try:
                # Select Village
                dropdown = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_element_located((By.XPATH, '/html/body/form/div[3]/div/div/div/div[2]/div/div/div/div/div[1]/div/div/div/select'))
                )
                select = Select(dropdown)
                select.select_by_visible_text(village)
                time.sleep(2)

                # Click View
                try:
                    view_btn = WebDriverWait(self.driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, '/html/body/form/div[3]/div/div/div/div[2]/div/div/div/div/div[2]/div/input[1]'))
                    )
                    view_btn.click()
                    self.log("  Clicked View, waiting for table...")
                except Exception as e:
                    self.log(f"  Could not click View: {e}")
                    continue

                # Wait for table
                try:
                    WebDriverWait(self.driver, 20).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "table"))
                    )
                    # Specific wait for the data table if possible, or just wait a bit
                    time.sleep(2) 
                except:
                    self.log("  Table not found or timed out.")
                    continue

                # Extract Table
                # We'll grab the HTML of the container or the specific table
                # User provided XPath for a header: /html/body/form/div[3]/div/div/div/div[2]/div/div/div/div/div[3]/div/div/table/tbody/tr[2]/th[2]
                # We can try to find the table within that container
                
                try:
                    # Try to find the main data table. It's usually the one with many rows.
                    # We can grab the div containing the table
                    table_container = self.driver.find_element(By.XPATH, '/html/body/form/div[3]/div/div/div/div[2]/div/div/div/div/div[3]')
                    table_html = table_container.get_attribute('outerHTML')
                    
                    dfs = pd.read_html(table_html)
                    if dfs:
                        # Find the right dataframe. Usually the largest one.
                        df = max(dfs, key=len)
                        
                        # Basic cleanup
                        # Ensure we have headers. If the first row looks like headers, good.
                        # We'll save it as is, and handle column mapping in generate_reports
                        
                        # Force all columns to string to prevent '1/10' -> Date conversion
                        df = df.astype(str)
                        
                        df.to_csv(file_path, index=False, encoding='utf-8-sig')
                        self.log(f"  Saved {len(df)} rows to {village}.csv")
                    else:
                        self.log("  No tables found in the view.")
                        
                except Exception as e:
                    self.log(f"  Error extracting table: {e}")

            except Exception as e:
                self.log(f"  Error processing {village}: {e}")
            
            time.sleep(1)

    def _safe_float(self, value):
        try:
            if pd.notnull(value) and str(value).strip() != "":
                return float(value)
        except Exception:
            pass
        return 0.0

    def _blank_financials(self):
        return {
            'Rent Arrear': 0.0, 'Rent Current': 0.0, 'Rent Interest': 0.0,
            'FWR Arrear': 0.0, 'FWR Current': 0.0, 'FWR Interest': 0.0,
            'CBWR Arrear': 0.0, 'CBWR Current': 0.0, 'CBWR Interest': 0.0,
            'Cess Arrear': 0.0, 'Cess Current': 0.0, 'Cess Interest': 0.0,
            'N.Cess Arrear': 0.0, 'N.Cess Current': 0.0, 'N.Cess Interest': 0.0
        }

    def _sanitize_sheet_name(self, name, used_names):
        cleaned = re.sub(r"[\[\]\:\*\?\/\\]", "_", str(name)).strip()
        if not cleaned:
            cleaned = "Village"

        base = cleaned[:31]
        candidate = base
        counter = 2
        while candidate.lower() in used_names:
            suffix = f"_{counter}"
            candidate = f"{base[:31-len(suffix)]}{suffix}"
            counter += 1

        used_names.add(candidate.lower())
        return candidate

    def generate_reports(self, session_folder=None, stop_event=None, unpaid_path=None, tenant_path=None, demand_path=None):
        # Determine paths
        if session_folder and os.path.exists(session_folder):
            self.log(f"Generating Reports for Session: {os.path.basename(session_folder)}")
            unpaid_dir = os.path.join(session_folder, "unpaid khatiyan")
            tenant_dir = os.path.join(session_folder, "tenant details")
            demand_dir = os.path.join(session_folder, "demand")
            output_dir = os.path.join(session_folder, "Final Reports")
        else:
            # Use custom paths if provided
            self.log("Using custom folder paths...")
            unpaid_dir = unpaid_path
            tenant_dir = tenant_path
            demand_dir = demand_path

            # Output to a 'Final Reports' folder next to the Unpaid folder, or a default location
            if unpaid_dir:
                output_dir = os.path.join(os.path.dirname(unpaid_dir), "Final Reports")
            else:
                self.log("Error: No session folder and no Unpaid folder provided.")
                return

        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        self.log(f"Unpaid Dir: {unpaid_dir}")
        self.log(f"Tenant Dir: {tenant_dir}")
        self.log(f"Demand Dir: {demand_dir}")
        self.log(f"Output Dir: {output_dir}")

        if unpaid_dir and os.path.exists(unpaid_dir):
            unpaid_files = glob.glob(os.path.join(unpaid_dir, "*.xls"))
            self.log(f"Found {len(unpaid_files)} villages to process.")
        else:
            self.log("Unpaid folder not found or empty.")
            return

        revenue_map = {
            'Rent': ('Rent Arrear', 'Rent Current', 'Rent Interest'),
            'Water Rate (FWR)': ('FWR Arrear', 'FWR Current', 'FWR Interest'),
            'Water Rate (CBWR)': ('CBWR Arrear', 'CBWR Current', 'CBWR Interest'),
            'Cess': ('Cess Arrear', 'Cess Current', 'Cess Interest'),
            'Nistar Cess': ('N.Cess Arrear', 'N.Cess Current', 'N.Cess Interest')
        }
        output_columns = [
            'Khata No', 'Tenant Name',
            'Rent Arrear', 'Rent Current', 'Rent Interest',
            'FWR Arrear', 'FWR Current', 'FWR Interest',
            'CBWR Arrear', 'CBWR Current', 'CBWR Interest',
            'Cess Arrear', 'Cess Current', 'Cess Interest',
            'N.Cess Arrear', 'N.Cess Current', 'N.Cess Interest',
            'Total'
        ]

        report_sheets = []
        village_titles = {}
        used_sheet_names = set()

        def normalize_khata(k):
            s = str(k).strip()
            if s.endswith(".0"):
                s = s[:-2]
            s = s.replace(" ", "")
            return s

        for i, u_file in enumerate(unpaid_files):
            if stop_event and stop_event.is_set():
                self.log("Report generation stopped.")
                break

            village_name = os.path.splitext(os.path.basename(u_file))[0]
            self.log(f"Processing [{i+1}/{len(unpaid_files)}] {village_name}...")

            # Load Unpaid Khatiyan
            khatas = []
            try:
                dfs = pd.read_html(u_file)
                if dfs:
                    df = dfs[0]
                    if len(df) > 2:
                        raw_khatas = df.iloc[2:, 0].dropna().astype(str).tolist()
                        khatas = [k.strip() for k in raw_khatas if k.strip() and k.lower() != 'nan']
            except Exception as e:
                self.log(f"  Error reading Unpaid Khatiyan: {e}")
                continue

            if not khatas:
                self.log("  No Khata numbers found. Skipping.")
                continue

            # Load Tenant Map
            t_file_csv = os.path.join(tenant_dir, f"{village_name}.csv")
            t_file_xlsx = os.path.join(tenant_dir, f"{village_name}.xlsx")
            tenant_map = {}

            if os.path.exists(t_file_csv):
                try:
                    df_raw = pd.read_csv(t_file_csv, header=None, dtype=str)
                    header_idx = 0
                    for idx, row in df_raw.iterrows():
                        row_str = row.astype(str).str.lower().tolist()
                        has_khata = any('khatiyan' in s or 'khata' in s for s in row_str)
                        has_tenant = any('tenant' in s or 'name' in s for s in row_str)
                        non_nan = [x for x in row_str if x != 'nan']
                        is_distinct = len(set(non_nan)) > 1
                        if has_khata and has_tenant and is_distinct:
                            header_idx = idx
                            break

                    df_t = pd.read_csv(t_file_csv, header=header_idx, dtype=str)

                    khata_col = None
                    name_col = None
                    for col in df_t.columns:
                        c_lower = str(col).lower()
                        if 'khata' in c_lower or 'khatiyan' in c_lower:
                            khata_col = col
                        if 'tenant' in c_lower or 'name' in c_lower or 'raiyat' in c_lower:
                            name_col = col

                    if khata_col is None:
                        khata_col = df_t.columns[0]
                    if name_col is None:
                        name_col = df_t.columns[1] if len(df_t.columns) > 1 else df_t.columns[0]

                    for _, row in df_t.iterrows():
                        k = str(row[khata_col]).strip()
                        n = str(row[name_col]).strip()
                        if k == n:
                            continue
                        if k and k.lower() != 'nan' and k.lower() != 'khatiyan':
                            tenant_map[k] = n
                except Exception as e:
                    self.log(f"  Error reading Tenant CSV: {e}")
            elif os.path.exists(t_file_xlsx):
                try:
                    df_t = pd.read_excel(t_file_xlsx, dtype={0: str})
                    for _, row in df_t.iterrows():
                        k = str(row.iloc[0]).strip()
                        n = str(row.iloc[1]).strip()
                        if k and k.lower() != 'nan':
                            tenant_map[k] = n
                except Exception as e:
                    self.log(f"  Error reading Tenant Excel: {e}")
            else:
                self.log("  Warning: Tenant file not found (checked .csv and .xlsx).")

            tenant_map_norm = {}
            for k, n in tenant_map.items():
                k_norm = normalize_khata(k)
                if k_norm:
                    tenant_map_norm[k_norm] = n

            # Load Demand Data
            d_file = os.path.join(demand_dir, f"{village_name}.csv")
            demand_data_norm = {}
            if os.path.exists(d_file):
                try:
                    df_d = pd.read_csv(d_file, dtype={'Khata No': str})
                    for _, row in df_d.iterrows():
                        k_norm = normalize_khata(row.get('Khata No'))
                        if not k_norm:
                            continue

                        rev_type = str(row.get('Revenue Type', '')).strip()
                        if k_norm not in demand_data_norm:
                            demand_data_norm[k_norm] = self._blank_financials()

                        if rev_type in revenue_map:
                            arrear_key, current_key, interest_key = revenue_map[rev_type]
                            demand_data_norm[k_norm][arrear_key] += self._safe_float(row.get('Arrear'))
                            demand_data_norm[k_norm][current_key] += self._safe_float(row.get('Current'))
                            demand_data_norm[k_norm][interest_key] += self._safe_float(row.get('Interest'))
                except Exception as e:
                    self.log(f"  Error reading Demand file: {e}")
            else:
                self.log("  Warning: Demand file not found.")

            rows = []
            for k_raw in khatas:
                k_norm = normalize_khata(k_raw)
                fin = demand_data_norm.get(k_norm, self._blank_financials())
                row = {
                    'Khata No': k_raw,
                    'Tenant Name': tenant_map_norm.get(k_norm, "N/A"),
                    'Rent Arrear': fin['Rent Arrear'],
                    'Rent Current': fin['Rent Current'],
                    'Rent Interest': fin['Rent Interest'],
                    'FWR Arrear': fin['FWR Arrear'],
                    'FWR Current': fin['FWR Current'],
                    'FWR Interest': fin['FWR Interest'],
                    'CBWR Arrear': fin['CBWR Arrear'],
                    'CBWR Current': fin['CBWR Current'],
                    'CBWR Interest': fin['CBWR Interest'],
                    'Cess Arrear': fin['Cess Arrear'],
                    'Cess Current': fin['Cess Current'],
                    'Cess Interest': fin['Cess Interest'],
                    'N.Cess Arrear': fin['N.Cess Arrear'],
                    'N.Cess Current': fin['N.Cess Current'],
                    'N.Cess Interest': fin['N.Cess Interest']
                }
                row['Total'] = sum(row[col] for col in output_columns[2:-1])
                rows.append(row)

            df_out = pd.DataFrame(rows, columns=output_columns)

            if not df_out.empty:
                sums = df_out.iloc[:, 2:].sum()
                total_row = {col: '' for col in output_columns}
                total_row['Khata No'] = 'TOTAL'
                for col in output_columns[2:]:
                    total_row[col] = sums[col]
                df_out = pd.concat([df_out, pd.DataFrame([total_row])], ignore_index=True)

            sheet_name = self._sanitize_sheet_name(village_name, used_sheet_names)
            village_titles[sheet_name] = village_name
            report_sheets.append((sheet_name, df_out))

        if not report_sheets:
            self.log("No reports were generated.")
            return

        out_path = os.path.join(output_dir, "Final Reports.xlsx")
        try:
            with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
                for sheet_name, df_out in report_sheets:
                    df_out.to_excel(writer, index=False, sheet_name=sheet_name)
            self.format_excel(out_path, village_titles)
            self.log(f"Saved workbook: {os.path.basename(out_path)} ({len(report_sheets)} villages)")
        except Exception as e:
            self.log(f"Error saving workbook: {e}")
            return

        self.log("Report generation complete.")

    def format_excel(self, path, village_titles=None):
        from openpyxl import load_workbook
        from openpyxl.styles import Border, Side, Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter

        wb = load_workbook(path)
        if village_titles is None:
            village_titles = {}

        for ws in wb.worksheets:
            village_name = village_titles.get(ws.title, ws.title)

            # Insert 4 rows at top, delete old header (now at row 5)
            ws.insert_rows(1, 4)
            ws.delete_rows(5, 1)

            # Row 1: "GENERATED BY SKS"
            ws.merge_cells('A1:R1')
            ws['A1'].value = "GENERATED BY SKS "
            ws['A1'].fill = PatternFill(start_color="FFFFFF00", end_color="FFFFFF00", fill_type="solid")
            ws['A1'].alignment = Alignment(horizontal="center", vertical="center")

            # Row 2: Title
            ws.merge_cells('A2:R2')
            ws['A2'].value = f"M Form for the Village {village_name}"
            ws['A2'].font = Font(bold=True)
            ws['A2'].alignment = Alignment(horizontal="center", vertical="center")

            # Rows 3-4: Two-row merged headers
            header_font = Font(bold=True)
            header_align = Alignment(horizontal="center", vertical="center")

            ws.merge_cells('A3:A4')
            ws['A3'].value = "KHATA"
            ws['A3'].font = header_font
            ws['A3'].alignment = header_align

            ws.merge_cells('B3:B4')
            ws['B3'].value = "Khatadar"
            ws['B3'].font = header_font
            ws['B3'].alignment = header_align

            # RENT
            ws.merge_cells('C3:E3')
            ws['C3'].value = "RENT"
            ws['C3'].font = header_font
            ws['C3'].alignment = header_align
            ws['C4'].value = "ARREAR"
            ws['D4'].value = "CURRENT"
            ws['E4'].value = "INTEREST"

            # FWR
            ws.merge_cells('F3:H3')
            ws['F3'].value = "FWR"
            ws['F3'].font = header_font
            ws['F3'].alignment = header_align
            ws['F4'].value = "ARREAR"
            ws['G4'].value = "CURRENT"
            ws['H4'].value = "INTEREST"

            # CBWR
            ws.merge_cells('I3:K3')
            ws['I3'].value = "CBWR"
            ws['I3'].font = header_font
            ws['I3'].alignment = header_align
            ws['I4'].value = "ARREAR"
            ws['J4'].value = "CURRENT"
            ws['K4'].value = "INTEREST"

            # CESS
            ws.merge_cells('L3:N3')
            ws['L3'].value = "CESS"
            ws['L3'].font = header_font
            ws['L3'].alignment = header_align
            ws['L4'].value = "ARREAR"
            ws['M4'].value = "CURRENT"
            ws['N4'].value = "INTEREST"

            # N.CESS
            ws.merge_cells('O3:Q3')
            ws['O3'].value = "N.CESS"
            ws['O3'].font = header_font
            ws['O3'].alignment = header_align
            ws['O4'].value = "ARREAR"
            ws['P4'].value = "CURRENT"
            ws['Q4'].value = "INTEREST"

            # Total
            ws.merge_cells('R3:R4')
            ws['R3'].value = "Total"
            ws['R3'].font = header_font
            ws['R3'].alignment = header_align

            for col in range(3, 18):
                ws.cell(row=4, column=col).font = header_font
                ws.cell(row=4, column=col).alignment = header_align

            # Apply borders and formatting to all cells
            thin_border = Border(
                left=Side(style='thin'),
                right=Side(style='thin'),
                top=Side(style='thin'),
                bottom=Side(style='thin')
            )

            for row in ws.iter_rows(min_row=1, max_row=ws.max_row, min_col=1, max_col=18):
                for cell in row:
                    cell.border = thin_border
                    if cell.row >= 5 and cell.col_idx >= 3 and isinstance(cell.value, (int, float)):
                        cell.number_format = '0.00'
                    if cell.row >= 5 and cell.col_idx <= 2:
                        cell.alignment = Alignment(horizontal="center", vertical="center")

            # Auto-fit column widths
            for col_idx in range(1, 19):
                col_letter = get_column_letter(col_idx)
                max_length = 0
                for cell in ws[col_letter]:
                    try:
                        if cell.value:
                            max_length = max(max_length, len(str(cell.value)))
                    except Exception:
                        pass
                ws.column_dimensions[col_letter].width = max_length + 2

        wb.save(path)

    def close(self):
        if self.driver:
            self.driver.quit()
            self.log("Browser closed.")
