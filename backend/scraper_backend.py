import os
import time
import pandas as pd
import glob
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
        options = webdriver.ChromeOptions()

        # VNC/Codespaces options
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument(f'--display={os.environ.get("DISPLAY", ":99")}')

        # Download preferences
        prefs = {
            "download.default_directory": self.download_path if hasattr(self, 'download_path') else '/tmp',
            "download.prompt_for_download": False,
            "download.directory_upgrade": True
        }
        options.add_experimental_option("prefs", prefs)

        self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
        self.driver.set_window_size(1920, 1080)
        self.log("Browser initialized successfully")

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

        # No repair needed for CSVs
        
        # 2. Process Villages
        if unpaid_dir and os.path.exists(unpaid_dir):
            unpaid_files = glob.glob(os.path.join(unpaid_dir, "*.xls"))
            self.log(f"Found {len(unpaid_files)} villages to process.")
        else:
            self.log("Unpaid folder not found or empty.")
            return
        
        for i, u_file in enumerate(unpaid_files):
            if stop_event and stop_event.is_set():
                self.log("Report generation stopped.")
                break

            village_name = os.path.splitext(os.path.basename(u_file))[0]
            self.log(f"Processing [{i+1}/{len(unpaid_files)}] {village_name}...")
            
            # Load Unpaid Khatiyan (HTML)
            khatas = []
            try:
                dfs = pd.read_html(u_file)
                if dfs:
                    df = dfs[0]
                    if len(df) > 2:
                        # Force string conversion and strip
                        raw_khatas = df.iloc[2:, 0].dropna().astype(str).tolist()
                        khatas = [k.strip() for k in raw_khatas if k.strip() and k.lower() != 'nan']
            except Exception as e:
                self.log(f"  Error reading Unpaid Khatiyan: {e}")
                continue

            if not khatas:
                self.log("  No Khata numbers found. Skipping.")
                continue

            # Load Tenant Map (CSV now)
            # Try .csv first, fallback to .xlsx if legacy
            t_file_csv = os.path.join(tenant_dir, f"{village_name}.csv")
            t_file_xlsx = os.path.join(tenant_dir, f"{village_name}.xlsx")
            
            tenant_map = {}
            
            if os.path.exists(t_file_csv):
                try:
                    # Read CSV with header=None first to find the real header
                    df_raw = pd.read_csv(t_file_csv, header=None, dtype=str)
                    
                    header_idx = 0
                    # Search for header row
                    for idx, row in df_raw.iterrows():
                        row_str = row.astype(str).str.lower().tolist()
                        
                        # Check for keywords
                        has_khata = any('khatiyan' in s or 'khata' in s for s in row_str)
                        has_tenant = any('tenant' in s or 'name' in s for s in row_str)
                        
                        # Check if row has distinct values (Title row usually has same value repeated or NaNs)
                        # We filter out rows where all non-nan values are identical
                        non_nan = [x for x in row_str if x != 'nan']
                        is_distinct = len(set(non_nan)) > 1
                        
                        if has_khata and has_tenant and is_distinct:
                            header_idx = idx
                            break
                    
                    # Reload with correct header
                    df_t = pd.read_csv(t_file_csv, header=header_idx, dtype=str)
                    
                    khata_col = None
                    name_col = None
                    
                    # Check headers
                    for col in df_t.columns:
                        c_lower = str(col).lower()
                        if 'khata' in c_lower or 'khatiyan' in c_lower:
                            khata_col = col
                        if 'tenant' in c_lower or 'name' in c_lower or 'raiyat' in c_lower:
                            name_col = col
                            
                    # Fallback to indices if headers not found
                    if khata_col is None: khata_col = df_t.columns[0]
                    if name_col is None: name_col = df_t.columns[1] if len(df_t.columns) > 1 else df_t.columns[0]

                    for idx, row in df_t.iterrows():
                        k = str(row[khata_col]).strip()
                        n = str(row[name_col]).strip()
                        
                        # Skip if Khata is same as Name (likely title row leak)
                        if k == n:
                            continue
                            
                        if k and k.lower() != 'nan' and k.lower() != 'khatiyan': 
                            tenant_map[k] = n
                except Exception as e:
                    self.log(f"  Error reading Tenant CSV: {e}")
            
            elif os.path.exists(t_file_xlsx):
                 # Legacy Excel support
                try:
                    df_t = pd.read_excel(t_file_xlsx, dtype={0: str})
                    for idx, row in df_t.iterrows():
                        k = str(row.iloc[0]).strip()
                        n = str(row.iloc[1]).strip()
                        if k and k.lower() != 'nan':
                            tenant_map[k] = n
                except Exception as e:
                    self.log(f"  Error reading Tenant Excel: {e}")
            else:
                self.log("  Warning: Tenant file not found (checked .csv and .xlsx).")

            # Load Demand Data
            d_file = os.path.join(demand_dir, f"{village_name}.csv")
            demand_data = {}
            if os.path.exists(d_file):
                try:
                    # Read CSV with dtype=str for Khata No to prevent date conversion
                    df_d = pd.read_csv(d_file, dtype={'Khata No': str})
                    
                    for idx, row in df_d.iterrows():
                        khata = str(row['Khata No']).strip()
                        rev_type = str(row['Revenue Type']).strip()
                        
                        if khata not in demand_data:
                            demand_data[khata] = {
                                'Rent Arrear': 0.0, 'Rent Current': 0.0,
                                'FWR Arrear': 0.0, 'FWR Current': 0.0,
                                'CBWR Arrear': 0.0, 'CBWR Current': 0.0,
                                'Cess Arrear': 0.0, 'Cess Current': 0.0,
                                'N.Cess Arrear': 0.0, 'N.Cess Current': 0.0
                            }

                        arr = float(row['Arrear']) if pd.notnull(row['Arrear']) and str(row['Arrear']).strip() != '' else 0.0
                        curr = float(row['Current']) if pd.notnull(row['Current']) and str(row['Current']).strip() != '' else 0.0

                        if rev_type == 'Rent':
                            demand_data[khata]['Rent Arrear'] += arr
                            demand_data[khata]['Rent Current'] += curr
                        elif rev_type == 'Water Rate (FWR)':
                            demand_data[khata]['FWR Arrear'] += arr
                            demand_data[khata]['FWR Current'] += curr
                        elif rev_type == 'Water Rate (CBWR)':
                            demand_data[khata]['CBWR Arrear'] += arr
                            demand_data[khata]['CBWR Current'] += curr
                        elif rev_type == 'Cess':
                            demand_data[khata]['Cess Arrear'] += arr
                            demand_data[khata]['Cess Current'] += curr
                        elif rev_type == 'Nistar Cess':
                            demand_data[khata]['N.Cess Arrear'] += arr
                            demand_data[khata]['N.Cess Current'] += curr
                except Exception as e:
                    self.log(f"  Error reading Demand file: {e}")
            else:
                self.log("  Warning: Demand file not found.")

            # Merge Data
            rows = []
            
            def normalize_khata(k):
                s = str(k).strip()
                if s.endswith(".0"):
                    s = s[:-2]
                s = s.replace(" ", "")
                return s

            # Re-load Tenant Map with normalization
            tenant_map_norm = {}
            # We already loaded tenant_map, just normalize it
            for k, n in tenant_map.items():
                k_norm = normalize_khata(k)
                if k_norm:
                    tenant_map_norm[k_norm] = n

            # Re-load Demand Data with normalization
            demand_data_norm = {}
            if os.path.exists(d_file):
                try:
                    df_d = pd.read_csv(d_file)
                    for idx, row in df_d.iterrows():
                        k_raw = row['Khata No']
                        k_norm = normalize_khata(k_raw)
                        rev_type = str(row['Revenue Type']).strip()
                        
                        if k_norm not in demand_data_norm:
                            demand_data_norm[k_norm] = {
                                'Rent Arrear': 0.0, 'Rent Current': 0.0,
                                'FWR Arrear': 0.0, 'FWR Current': 0.0,
                                'CBWR Arrear': 0.0, 'CBWR Current': 0.0,
                                'Cess Arrear': 0.0, 'Cess Current': 0.0,
                                'N.Cess Arrear': 0.0, 'N.Cess Current': 0.0
                            }
                        
                        arr = float(row['Arrear']) if pd.notnull(row['Arrear']) and str(row['Arrear']).strip() != '' else 0.0
                        curr = float(row['Current']) if pd.notnull(row['Current']) and str(row['Current']).strip() != '' else 0.0
                        
                        if rev_type == 'Rent':
                            demand_data_norm[k_norm]['Rent Arrear'] += arr
                            demand_data_norm[k_norm]['Rent Current'] += curr
                        elif rev_type == 'Water Rate (FWR)':
                            demand_data_norm[k_norm]['FWR Arrear'] += arr
                            demand_data_norm[k_norm]['FWR Current'] += curr
                        elif rev_type == 'Water Rate (CBWR)':
                            demand_data_norm[k_norm]['CBWR Arrear'] += arr
                            demand_data_norm[k_norm]['CBWR Current'] += curr
                        elif rev_type == 'Cess':
                            demand_data_norm[k_norm]['Cess Arrear'] += arr
                            demand_data_norm[k_norm]['Cess Current'] += curr
                        elif rev_type == 'Nistar Cess':
                            demand_data_norm[k_norm]['N.Cess Arrear'] += arr
                            demand_data_norm[k_norm]['N.Cess Current'] += curr
                except:
                    pass

            for k_raw in khatas:
                k_norm = normalize_khata(k_raw)
                name = tenant_map_norm.get(k_norm, "N/A")
                
                fin = demand_data_norm.get(k_norm, {
                    'Rent Arrear': 0.0, 'Rent Current': 0.0,
                    'FWR Arrear': 0.0, 'FWR Current': 0.0,
                    'CBWR Arrear': 0.0, 'CBWR Current': 0.0,
                    'Cess Arrear': 0.0, 'Cess Current': 0.0,
                    'N.Cess Arrear': 0.0, 'N.Cess Current': 0.0
                })
                
                row = {
                    'Khata No': k_raw,
                    'Tenant Name': name,
                    'Rent Arrear': fin['Rent Arrear'],
                    'Rent Current': fin['Rent Current'],
                    'FWR Arrear': fin['FWR Arrear'],
                    'FWR Current': fin['FWR Current'],
                    'CBWR Arrear': fin['CBWR Arrear'],
                    'CBWR Current': fin['CBWR Current'],
                    'Cess Arrear': fin['Cess Arrear'],
                    'Cess Current': fin['Cess Current'],
                    'N.Cess Arrear': fin['N.Cess Arrear'],
                    'N.Cess Current': fin['N.Cess Current'],
                    'Total': sum(fin.values())
                }
                rows.append(row)
            
            # Create DataFrame
            df_out = pd.DataFrame(rows)
            
            # Add Total Row
            if not df_out.empty:
                sums = df_out.iloc[:, 2:].sum()
                total_row = {
                    'Khata No': 'TOTAL',
                    'Tenant Name': '',
                    'Rent Arrear': sums['Rent Arrear'],
                    'Rent Current': sums['Rent Current'],
                    'FWR Arrear': sums['FWR Arrear'],
                    'FWR Current': sums['FWR Current'],
                    'CBWR Arrear': sums['CBWR Arrear'],
                    'CBWR Current': sums['CBWR Current'],
                    'Cess Arrear': sums['Cess Arrear'],
                    'Cess Current': sums['Cess Current'],
                    'N.Cess Arrear': sums['N.Cess Arrear'],
                    'N.Cess Current': sums['N.Cess Current'],
                    'Total': sums['Total']
                }
                df_out = pd.concat([df_out, pd.DataFrame([total_row])], ignore_index=True)
            
            # Save and Format
            out_path = os.path.join(output_dir, f"{village_name}.xlsx")
            try:
                df_out.to_excel(out_path, index=False)
                self.format_excel(out_path, village_name)
                self.log(f"  Saved: {os.path.basename(out_path)}")
            except Exception as e:
                self.log(f"  Error saving report: {e}")

        self.log("Report generation complete.")

    def format_excel(self, path, village_name=""):
        from openpyxl import load_workbook
        from openpyxl.styles import Border, Side, Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter

        wb = load_workbook(path)
        ws = wb.active

        # Insert 4 rows at top, delete old header (now at row 5)
        ws.insert_rows(1, 4)
        ws.delete_rows(5, 1)

        # Row 1: "GENERATED BY SKS"
        ws.merge_cells('A1:M1')
        ws['A1'].value = "GENERATED BY SKS "
        ws['A1'].fill = PatternFill(start_color="FFFFFF00", end_color="FFFFFF00", fill_type="solid")
        ws['A1'].alignment = Alignment(horizontal="center", vertical="center")

        # Row 2: Title
        ws.merge_cells('A2:M2')
        ws['A2'].value = f"M Form for the Village {village_name}"
        ws['A2'].font = Font(bold=True)
        ws['A2'].alignment = Alignment(horizontal="center", vertical="center")

        # Rows 3-4: Two-row merged headers
        header_font = Font(bold=True)
        header_align = Alignment(horizontal="center", vertical="center")

        # Column A: KHATA
        ws.merge_cells('A3:A4')
        ws['A3'].value = "KHATA"
        ws['A3'].font = header_font
        ws['A3'].alignment = header_align

        # Column B: Khatadar
        ws.merge_cells('B3:B4')
        ws['B3'].value = "Khatadar"
        ws['B3'].font = header_font
        ws['B3'].alignment = header_align

        # Columns C-D: RENT
        ws.merge_cells('C3:D3')
        ws['C3'].value = "RENT"
        ws['C3'].font = header_font
        ws['C3'].alignment = header_align
        ws['C4'].value = "ARREAR"
        ws['C4'].font = header_font
        ws['C4'].alignment = header_align
        ws['D4'].value = "CURRENT"
        ws['D4'].font = header_font
        ws['D4'].alignment = header_align

        # Columns E-F: FWR
        ws.merge_cells('E3:F3')
        ws['E3'].value = "FWR"
        ws['E3'].font = header_font
        ws['E3'].alignment = header_align
        ws['E4'].value = "ARREAR"
        ws['E4'].font = header_font
        ws['E4'].alignment = header_align
        ws['F4'].value = "CURRENT"
        ws['F4'].font = header_font
        ws['F4'].alignment = header_align

        # Columns G-H: CBWR
        ws.merge_cells('G3:H3')
        ws['G3'].value = "CBWR"
        ws['G3'].font = header_font
        ws['G3'].alignment = header_align
        ws['G4'].value = "ARREAR"
        ws['G4'].font = header_font
        ws['G4'].alignment = header_align
        ws['H4'].value = "CURRENT"
        ws['H4'].font = header_font
        ws['H4'].alignment = header_align

        # Columns I-J: CESS
        ws.merge_cells('I3:J3')
        ws['I3'].value = "CESS"
        ws['I3'].font = header_font
        ws['I3'].alignment = header_align
        ws['I4'].value = "ARREAR"
        ws['I4'].font = header_font
        ws['I4'].alignment = header_align
        ws['J4'].value = "CURRENT"
        ws['J4'].font = header_font
        ws['J4'].alignment = header_align

        # Columns K-L: N.CESS
        ws.merge_cells('K3:L3')
        ws['K3'].value = "N.CESS"
        ws['K3'].font = header_font
        ws['K3'].alignment = header_align
        ws['K4'].value = "ARREAR"
        ws['K4'].font = header_font
        ws['K4'].alignment = header_align
        ws['L4'].value = "CURRENT"
        ws['L4'].font = header_font
        ws['L4'].alignment = header_align

        # Column M: Total
        ws.merge_cells('M3:M4')
        ws['M3'].value = "Total"
        ws['M3'].font = header_font
        ws['M3'].alignment = header_align

        # Apply borders and formatting to all cells
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        for row in ws.iter_rows(min_row=1, max_row=ws.max_row, min_col=1, max_col=13):
            for cell in row:
                cell.border = thin_border
                # Number formatting for data rows (row 5+) columns C-M
                if cell.row >= 5 and cell.col_idx >= 3 and isinstance(cell.value, (int, float)):
                    cell.number_format = '0.00'
                # Center align Khata and Tenant columns
                if cell.row >= 5 and cell.col_idx <= 2:
                    cell.alignment = Alignment(horizontal="center", vertical="center")

        # Auto-fit column widths
        for col_idx in range(1, 14):
            col_letter = get_column_letter(col_idx)
            max_length = 0
            for cell in ws[col_letter]:
                try:
                    if cell.value:
                        max_length = max(max_length, len(str(cell.value)))
                except:
                    pass
            ws.column_dimensions[col_letter].width = max_length + 2

        wb.save(path)

    def close(self):
        if self.driver:
            self.driver.quit()
            self.log("Browser closed.")
