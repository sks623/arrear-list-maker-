import os
import glob
import pandas as pd
import time
from openpyxl.styles import Border, Side, Alignment, Font

def get_latest_session_folder(base_dir):
    folders = glob.glob(os.path.join(base_dir, "Arrear *"))
    if not folders:
        return None
    # Sort by creation time
    return max(folders, key=os.path.getctime)

def repair_tenant_files(folder):
    print(f"Repairing Tenant Files in {folder}...")
    files = glob.glob(os.path.join(folder, "*.xlsx"))
    total = len(files)
    print(f"Found {total} files to check.")
    
    count = 0
    skipped = 0
    
    for i, path in enumerate(files):
        if i % 50 == 0 or i < 5:
            print(f"  Checking file {i+1}/{total}: {os.path.basename(path)}")
            
        try:
            file_size = os.path.getsize(path)
            if file_size == 0:
                continue

            with open(path, 'rb') as f:
                # Read only the last 64KB + 22 bytes
                seek_pos = max(0, file_size - 66000)
                f.seek(seek_pos)
                tail_data = f.read()
            
            idx = tail_data.rfind(b'\x50\x4b\x05\x06')
            if idx != -1:
                abs_eocd_pos = seek_pos + idx
                
                if idx + 22 <= len(tail_data):
                    comment_len = int.from_bytes(tail_data[idx+20:idx+22], 'little')
                    expected_end = abs_eocd_pos + 22 + comment_len
                    
                    if file_size > expected_end:
                        with open(path, 'r+b') as f:
                            f.truncate(expected_end)
                        count += 1
                        print(f"    Repaired: {os.path.basename(path)}")
                    else:
                        skipped += 1
        except Exception as e:
            print(f"  Error repairing {os.path.basename(path)}: {e}")
            
    print(f"  Repaired {count} files. Skipped {skipped} valid files.")
def load_unpaid_khatiyan(path):
    try:
        # Read HTML, assuming table is at index 0
        dfs = pd.read_html(path)
        if not dfs: return []
        df = dfs[0]
        
        # Data usually starts at row index 2, Column 0 is Khata No
        # Filter rows where Col 0 looks like a Khata No (contains '/')
        # Or just take all rows from index 2 onwards
        if len(df) > 2:
            raw_khatas = df.iloc[2:, 0].dropna().astype(str).tolist()
            # Clean up: remove "Total" or empty strings
            khatas = [str(k).strip() for k in raw_khatas if str(k).strip() and str(k).lower() != 'nan']
            return khatas
        return []
    except Exception as e:
        print(f"  Error reading Unpaid Khatiyan {os.path.basename(path)}: {e}")
        return []

def load_tenant_map(path):
    mapping = {}
    try:
        df = pd.read_excel(path)
        # Assume Col 0 = Khata No, Col 1 = Name
        # Iterate through rows
        for index, row in df.iterrows():
            k = str(row.iloc[0])
            n = str(row.iloc[1])
            if '/' in k: # Valid Khata No
                mapping[k] = n
    except Exception as e:
        print(f"  Error reading Tenant List {os.path.basename(path)}: {e}")
    return mapping

def load_demand_data(path):
    data = {} # Key: Khata No, Value: {Rent_Arr: 0, Rent_Curr: 0, ...}
    try:
        df = pd.read_csv(path)
        # Columns: Khata No, Revenue Type, As Per Bhulekh, Arrear, Interest, Current, Total
        
        for index, row in df.iterrows():
            khata = str(row['Khata No'])
            rev_type = str(row['Revenue Type']).strip()
            
            if khata not in data:
                data[khata] = {
                    'Rent Arrear': 0.0, 'Rent Current': 0.0,
                    'Cess Arrear': 0.0, 'Cess Current': 0.0,
                    'N.Cess Arrear': 0.0, 'N.Cess Current': 0.0
                }
            
            arr = float(row['Arrear']) if pd.notnull(row['Arrear']) and row['Arrear'] != '' else 0.0
            curr = float(row['Current']) if pd.notnull(row['Current']) and row['Current'] != '' else 0.0
            
            if rev_type == 'Rent':
                data[khata]['Rent Arrear'] += arr
                data[khata]['Rent Current'] += curr
            elif rev_type == 'Cess':
                data[khata]['Cess Arrear'] += arr
                data[khata]['Cess Current'] += curr
            elif rev_type == 'Nistar Cess':
                data[khata]['N.Cess Arrear'] += arr
                data[khata]['N.Cess Current'] += curr
                
    except Exception as e:
        print(f"  Error reading Demand CSV {os.path.basename(path)}: {e}")
    return data

def format_excel(path):
    # Use openpyxl to add borders and number format
    from openpyxl import load_workbook
    wb = load_workbook(path)
    ws = wb.active
    
    thin_border = Border(left=Side(style='thin'), 
                         right=Side(style='thin'), 
                         top=Side(style='thin'), 
                         bottom=Side(style='thin'))
    
    for row in ws.iter_rows():
        for cell in row:
            cell.border = thin_border
            # Number format for columns C to I (3 to 9)
            if cell.col_idx >= 3 and isinstance(cell.value, (int, float)):
                cell.number_format = '0.00'
    
    # Auto-fit columns (approximate)
    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = (max_length + 2)
        ws.column_dimensions[column].width = adjusted_width

    wb.save(path)

def main():
    base_dir = r"d:/coding/arrear list maker"
    session_folder = get_latest_session_folder(base_dir)
    # session_folder = r"d:/coding/arrear list maker/Arrear 26-11-2025 12-39-13"
    
    if not session_folder:
        print("No session folder found!")
        return

    print(f"Processing Session: {os.path.basename(session_folder)}\n")
    
    # Paths
    unpaid_dir = os.path.join(session_folder, "unpaid khatiyan")
    tenant_dir = os.path.join(session_folder, "tenant details")
    demand_dir = os.path.join(session_folder, "demand")
    output_dir = os.path.join(session_folder, "Final Reports")
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # 1. Repair Tenant Files
    if os.path.exists(tenant_dir):
        repair_tenant_files(tenant_dir)
    
    # 2. Process Villages
    unpaid_files = glob.glob(os.path.join(unpaid_dir, "*.xls")) # Or .html depending on save
    
    print(f"Found {len(unpaid_files)} villages to process.\n")
    
    def normalize_khata(k):
        # Robust normalization
        s = str(k).strip()
        # Remove potential float .0 suffix if it exists
        if s.endswith(".0"):
            s = s[:-2]
        # Remove all internal spaces just in case
        s = s.replace(" ", "")
        return s

    for i, u_file in enumerate(unpaid_files):
        village_name = os.path.splitext(os.path.basename(u_file))[0]
        print(f"Processing [{i+1}/{len(unpaid_files)}] {village_name}...")
        
        # Load Data
        khatas = load_unpaid_khatiyan(u_file)
        if not khatas:
            print("  No Khata numbers found. Skipping.")
            continue
            
        # Find corresponding files
        t_file = os.path.join(tenant_dir, f"{village_name}.xlsx")
        d_file = os.path.join(demand_dir, f"{village_name}.csv")
        
        tenant_map = {}
        if os.path.exists(t_file):
            # Load with normalization
            try:
                df_t = pd.read_excel(t_file)
                for idx, row in df_t.iterrows():
                    k_raw = row.iloc[0]
                    name = row.iloc[1]
                    # Normalize key
                    k_norm = normalize_khata(k_raw)
                    if k_norm:
                        tenant_map[k_norm] = name
            except Exception as e:
                print(f"  Error reading Tenant List: {e}")
        else:
            print("  Warning: Tenant file not found.")
            
        demand_data = {}
        if os.path.exists(d_file):
            # Load with normalization
            try:
                df_d = pd.read_csv(d_file)
                for idx, row in df_d.iterrows():
                    k_raw = row['Khata No']
                    k_norm = normalize_khata(k_raw)
                    
                    rev_type = str(row['Revenue Type']).strip()
                    
                    if k_norm not in demand_data:
                        demand_data[k_norm] = {
                            'Rent Arrear': 0.0, 'Rent Current': 0.0,
                            'Cess Arrear': 0.0, 'Cess Current': 0.0,
                            'N.Cess Arrear': 0.0, 'N.Cess Current': 0.0
                        }
                    
                    arr = float(row['Arrear']) if pd.notnull(row['Arrear']) and str(row['Arrear']).strip() != '' else 0.0
                    curr = float(row['Current']) if pd.notnull(row['Current']) and str(row['Current']).strip() != '' else 0.0
                    
                    if rev_type == 'Rent':
                        demand_data[k_norm]['Rent Arrear'] += arr
                        demand_data[k_norm]['Rent Current'] += curr
                    elif rev_type == 'Cess':
                        demand_data[k_norm]['Cess Arrear'] += arr
                        demand_data[k_norm]['Cess Current'] += curr
                    elif rev_type == 'Nistar Cess':
                        demand_data[k_norm]['N.Cess Arrear'] += arr
                        demand_data[k_norm]['N.Cess Current'] += curr
            except Exception as e:
                print(f"  Error reading Demand CSV: {e}")
        else:
            print("  Warning: Demand file not found.")
            
        # Merge
        rows = []
        
        for k_raw in khatas:
            k_norm = normalize_khata(k_raw)
            
            name = tenant_map.get(k_norm, "N/A")
            
            fin = demand_data.get(k_norm, {
                'Rent Arrear': 0.0, 'Rent Current': 0.0,
                'Cess Arrear': 0.0, 'Cess Current': 0.0,
                'N.Cess Arrear': 0.0, 'N.Cess Current': 0.0
            })
            
            row = {
                'Khata No': k_raw, # Keep original format for display? Or normalized? Let's keep original.
                'Tenant Name': name,
                'Rent Arrear': fin['Rent Arrear'],
                'Rent Current': fin['Rent Current'],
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
                'Cess Arrear': sums['Cess Arrear'],
                'Cess Current': sums['Cess Current'],
                'N.Cess Arrear': sums['N.Cess Arrear'],
                'N.Cess Current': sums['N.Cess Current'],
                'Total': sums['Total']
            }
            df_out = pd.concat([df_out, pd.DataFrame([total_row])], ignore_index=True)
        
        # Save
        out_path = os.path.join(output_dir, f"{village_name}.xlsx")
        df_out.to_excel(out_path, index=False)
        
        # Format
        format_excel(out_path)
        print(f"  Saved report to {out_path}")

    print("\nAll Done!")

if __name__ == "__main__":
    main()
