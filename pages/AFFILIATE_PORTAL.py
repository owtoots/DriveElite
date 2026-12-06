import streamlit as st
import pandas as pd
import datetime
import sqlite3
import os
import random
import time
from PIL import Image, ImageOps
import numpy as np
from fpdf import FPDF
from streamlit_drawable_canvas import st_canvas
# --- Email Imports ---
import smtplib
from email.message import EmailMessage
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email import encoders
from database_utils import get_connection, send_sms_alert, send_alert_email
from streamlit_autorefresh import st_autorefresh
from database_utils import get_connection, init_db, patch_database

def main():
    # ==========================================
    # 1. PAGE CONFIG & LOGO
    # ==========================================
    st.set_page_config(page_title="DriveElite Affiliate", layout="wide")

    try:
        st.sidebar.image("logo.png", width=140)
    except:
        pass

    # ==========================================
    # 2. THE "CRYSTAL ELITE" CSS ENGINE
    # ==========================================
    st.markdown("""
<style>
    /* Mobile-Specific Overrides */
    @media (max-width: 768px) {
        .stImage, .stPDF, [data-testid="stForm"], [data-testid="stExpander"] {
            width: 100% !important;
            max-width: 100% !important;
        }
    }
    
    footer {visibility: hidden;}
    
    /* Fixed Image Styling */
    div[data-testid="stVerticalBlockBorderWrapper"] div[data-testid="stImage"] img {
        height: 200px !important;
        width: 100% !important;
        object-fit: cover !important;
        border-radius: 8px !important;
    }
    
    /* MASSIVE MENU ARROW (Matched to Green Theme) */
    [data-testid="collapsedControl"], [data-testid="stSidebarCollapsedControl"] {
        position: fixed !important;  
        display: flex !important;
        visibility: visible !important;
        opacity: 1 !important;
        align-items: center !important;
        justify-content: center !important;
        background-color: #22C55E !important; 
        border-radius: 50% !important;
        box-shadow: 0 4px 10px rgba(0,0,0,0.3) !important;
        top: 15px !important;
        left: 15px !important;
        padding: 8px !important;
        z-index: 999999 !important;
    }
    [data-testid="collapsedControl"] svg, [data-testid="stSidebarCollapsedControl"] svg {
        fill: #FFFFFF !important;
        color: #FFFFFF !important;
        width: 24px !important;
        height: 24px !important;
    }

    [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
        background-color: #F8FAFC !important;
        color: #0F172A !important;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif !important;
    }
    
    /* --- SIDEBAR & LOGO REORDER HACK --- */
    [data-testid="stSidebar"] {
        background-color: #FFFFFF !important;
        border-right: 1px solid #E2E8F0 !important;
    }
    [data-testid="stSidebarContent"] {
        display: flex !important;
        flex-direction: column !important;
    }
    [data-testid="stSidebarUserContent"] {
        order: 1 !important; 
        padding-top: 2rem !important;
        padding-bottom: 1.5rem !important; 
    }
    [data-testid="stSidebarNav"] {
        order: 2 !important; 
        padding-top: 1rem !important; 
    }
    
    [data-testid="stForm"], .stForm, div[data-testid="stExpander"], div.stMetric {
        background-color: #FFFFFF !important;
        padding: 20px !important;
        border-radius: 16px !important;
        border: 1px solid #E2E8F0 !important;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05) !important;
    }
    
    /* FRESH GREEN DASHBOARD BUTTONS */
    div.stButton > button, 
    [data-testid="stFormSubmitButton"] > button,
    [data-testid="stPopover"] > button,
    div[data-testid="stPopover"] > button {
        background-color: #22C55E !important;
        color: #FFFFFF !important;
        border: none !important;
        font-family: 'Segoe UI', Arial, sans-serif !important;
        font-size: 14px !important;  
        font-weight: 500 !important; 
        border-radius: 8px !important;
        padding: 10px 20px !important; 
        text-transform: uppercase !important;
        letter-spacing: 0.5px !important;
        transition: all 0.2s ease !important;
        box-shadow: 0 4px 6px rgba(34, 197, 94, 0.2) !important;
        -webkit-text-fill-color: #FFFFFF !important;
    }
    
    div.stButton > button p, 
    [data-testid="stFormSubmitButton"] > button p,
    [data-testid="stPopover"] > button p,
    div[data-testid="stPopover"] > button div {
        color: #FFFFFF !important;
        font-family: 'Segoe UI', Arial, sans-serif !important;
        font-size: 14px !important;  
        font-weight: 500 !important; 
        -webkit-text-fill-color: #FFFFFF !important;
    }

    [data-testid="stPopover"] > button svg,
    div[data-testid="stPopover"] > button svg {
        fill: #FFFFFF !important;
        color: #FFFFFF !important;
    }

    div.stButton > button:hover, 
    [data-testid="stFormSubmitButton"] > button:hover,
    [data-testid="stPopover"] > button:hover,
    div[data-testid="stPopover"] > button:hover {
        background-color: #16A34A !important;
        box-shadow: 0 6px 12px rgba(34, 197, 94, 0.3) !important;
        transform: translateY(-2px) !important;
    }
    
    div.stButton > button:active, 
    [data-testid="stFormSubmitButton"] > button:active,
    [data-testid="stPopover"] > button:active,
    div[data-testid="stPopover"] > button:active {
        background-color: #15803D !important;
        transform: translateY(0px) !important;
    }
</style>
""", unsafe_allow_html=True)

    # ==========================================
    # 3. DATABASE CONNECTION & SELF-REPAIR
    # ==========================================
    conn = get_connection()
    
    def auto_register_city_hook(conn, province, city):
        city_clean = city.strip().title()
        province_clean = province.strip().title()
        
        visayas_provinces = ["Cebu", "Negros Occidental", "Iloilo", "Bohol", "Leyte", "Negros Oriental", "Capiz", "Aklan"]
        mindanao_provinces = ["Davao Del Sur", "Cagayan De Oro", "Misamis Oriental", "Zamboanga Del Sur", "South Cotabato", "Agusan Del Norte"]
        
        if any(p.lower() in province_clean.lower() for p in visayas_provinces):
            region = "Visayas"
        elif any(p.lower() in province_clean.lower() for p in mindanao_provinces):
            region = "Mindanao"
        else:
            region = "Luzon" 

        try:
            conn.execute("""
                INSERT OR IGNORE INTO platform_cities (region, province, city, status) 
                VALUES (?, ?, ?, 'PENDING_LAUNCH')
            """, (region, province_clean, city_clean))
            conn.commit()
        except Exception as e:
            print(f"City auto-discovery error: {e}")
            
    def patch_database():
        try: conn.execute("ALTER TABLE vehicles ADD COLUMN or_img TEXT"); conn.commit()
        except: pass
        try: conn.execute("ALTER TABLE vehicles ADD COLUMN cr_img TEXT"); conn.commit()
        except: pass
        try: conn.execute("ALTER TABLE vehicles ADD COLUMN baseline_price REAL DEFAULT 0.0"); conn.commit()
        except: pass
        try: conn.execute("ALTER TABLE vehicles ADD COLUMN vehicle_age INTEGER DEFAULT 0"); conn.commit()    
        except: pass
        try: conn.execute("ALTER TABLE vehicles ADD COLUMN is_with_driver INTEGER DEFAULT 0"); conn.commit()  
        except: pass
        try: conn.execute("ALTER TABLE vehicles ADD COLUMN tire_pressure TEXT DEFAULT 'Standard specs'"); conn.commit()
        except: pass
        try: conn.execute("ALTER TABLE vehicles ADD COLUMN preferred_fuel TEXT DEFAULT 'Standard Unleaded'"); conn.commit()
        except: pass
        try: conn.execute("ALTER TABLE platform_users ADD COLUMN document_url TEXT"); conn.commit()
        except: pass
        try: conn.execute("ALTER TABLE vehicles ADD COLUMN admin_status TEXT DEFAULT 'PENDING'"); conn.commit()
        except: pass
        try: conn.execute("ALTER TABLE bookings ADD COLUMN handover_photos TEXT"); conn.commit()
        except: pass
        try: conn.execute("ALTER TABLE bookings ADD COLUMN handover_sig_renter TEXT"); conn.commit()
        except: pass
        try: conn.execute("ALTER TABLE bookings ADD COLUMN handover_sig_affiliate TEXT"); conn.commit()
        except: pass
        
        # Profile & Bank Columns for platform_users
        try: conn.execute("ALTER TABLE platform_users ADD COLUMN bank_name TEXT"); conn.commit()
        except: pass
        try: conn.execute("ALTER TABLE platform_users ADD COLUMN account_no TEXT"); conn.commit()
        except: pass
        try: conn.execute("ALTER TABLE platform_users ADD COLUMN bank_acc_name TEXT"); conn.commit()
        except: pass
        
        # Financial & Dispute Columns
        try: conn.execute("ALTER TABLE bookings ADD COLUMN damage_fee REAL DEFAULT 0.0"); conn.commit()
        except: pass
        try: conn.execute("ALTER TABLE bookings ADD COLUMN late_fee REAL DEFAULT 0.0"); conn.commit()
        except: pass
        try: conn.execute("ALTER TABLE bookings ADD COLUMN fuel_fee REAL DEFAULT 0.0"); conn.commit()
        except: pass
        try: conn.execute("ALTER TABLE bookings ADD COLUMN cleaning_fee REAL DEFAULT 0.0"); conn.commit()
        except: pass
        try: conn.execute("ALTER TABLE bookings ADD COLUMN rfid_fee REAL DEFAULT 0.0"); conn.commit() 
        except: pass
        try: conn.execute("ALTER TABLE bookings ADD COLUMN dispute_status TEXT DEFAULT 'CLEAN'"); conn.commit()
        except: pass
        
        try:
            conn.execute("CREATE TABLE IF NOT EXISTS admin_promos (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, message TEXT, target TEXT DEFAULT 'ALL USERS', active INTEGER DEFAULT 1)")
            conn.commit()
        except: pass
        
        # Chat Table
        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    booking_ref TEXT,
                    sender_username TEXT,
                    receiver_username TEXT,
                    message_text TEXT,
                    image_path TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
        except: pass
        try: conn.execute("ALTER TABLE chat_messages ADD COLUMN image_path TEXT"); conn.commit()
        except: pass
        try: conn.execute("ALTER TABLE chat_messages ADD COLUMN receiver_username TEXT"); conn.commit()
        except: pass

    patch_database()

    # RENDER SAFE UPLOAD DIRECTORY
    UPLOAD_DIR = os.path.join(os.getcwd(), "data", "uploads")
    if not os.path.exists(UPLOAD_DIR): 
        os.makedirs(UPLOAD_DIR, exist_ok=True)

    # ==========================================
    # 3.1 LIVE DATA LOADER (Uncached for Real-Time Status)
    # ==========================================
    def load_affiliate_bookings(username: str):
        query = """
            SELECT b.*, v.make, v.model, v.plate, v.is_with_driver, r.full_name as renter_name, r.contact_number as renter_contact, r.email as renter_email
            FROM bookings b
            JOIN vehicles v ON b.vehicle_id = v.id
            JOIN platform_users r ON b.renter_username = r.username
            WHERE v.owner_username = ? AND b.status NOT IN ('COMPLETED', 'CANCELLED', 'REJECTED')
            ORDER BY b.pickup_time ASC
        """
        df = pd.read_sql_query(query, conn, params=(username,))
        return df

    @st.cache_data(ttl=300, max_entries=50)
    def load_affiliate_fleet_cached(username: str):
        query = "SELECT id, make, model, plate, booking_status, admin_status, ref_no FROM vehicles WHERE owner_username = ?"
        df = pd.read_sql_query(query, conn, params=(username,))
        if not df.empty and 'booking_status' in df.columns:
            df['booking_status'] = df['booking_status'].astype('category')
        return df

    # --- FETCH DYNAMIC RATES & SETTINGS ---
    try:
        settings_df = pd.read_sql_query("SELECT renter_markup_pct, affiliate_share_pct FROM platform_settings WHERE id = 1", conn)
        if not settings_df.empty:
            r_markup = float(settings_df.iloc[0]['renter_markup_pct'])
            a_share_pct = float(settings_df.iloc[0]['affiliate_share_pct'])
        else:
            r_markup, a_share_pct = 0.07, 0.82 
    except:
        r_markup, a_share_pct = 0.07, 0.82

    try:
        cat_df = pd.read_sql_query("SELECT name, default_price FROM vehicle_categories", conn)
        FIXED_RATES = dict(zip(cat_df['name'], cat_df['default_price']))
    except Exception: 
        FIXED_RATES = {"Sedan": 1500.0, "SUV": 2500.0, "Van": 3000.0, "Luxury": 5000.0}

    # ==========================================
    # 4. UTILITIES & HELPERS
    # ==========================================
    if "temp_msg_affiliate" not in st.session_state:
        st.session_state.temp_msg_affiliate = ""

    def _optimize_and_save_image(uploaded_file, target_dir, prefix, max_size=(1200, 1200), quality=85):
        os.makedirs(target_dir, exist_ok=True)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        base_name, ext = os.path.splitext(uploaded_file.name)
        ext_lower = ext.lower()

        if ext_lower in ['.jpg', '.jpeg', '.png', '.webp']:
            try:
                img = Image.open(uploaded_file)
                img = ImageOps.exif_transpose(img)  # Fix phone photo rotation

                if img.mode in ("RGBA", "P"):
                    bg = Image.new("RGB", img.size, (255, 255, 255))
                    if img.mode == "RGBA":
                        bg.paste(img, mask=img.split()[3])
                    else:
                        bg.paste(img)
                    img = bg
                elif img.mode != "RGB":
                    img = img.convert("RGB")

                img.thumbnail(max_size, Image.Resampling.LANCZOS)

                filename = f"{prefix}{timestamp}_{base_name}.jpg"
                path = os.path.join(target_dir, filename)
                img.save(path, format="JPEG", quality=quality, optimize=True, progressive=True)
                return path
            except Exception as e:
                print(f"Image optimization fallback: {e}")

        # Fallback for PDFs or non-image files
        filename = f"{prefix}{timestamp}_{uploaded_file.name}"
        path = os.path.join(target_dir, filename)
        with open(path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        return path

    def save_file(uploaded_file):
        if uploaded_file:
            return _optimize_and_save_image(uploaded_file, "/data/uploads", prefix="", max_size=(1200, 1200), quality=85)
        return None

    def save_chat_image(uploaded_file, booking_ref):
        if uploaded_file:
            return _optimize_and_save_image(uploaded_file, UPLOAD_DIR, prefix=f"chat_{booking_ref}_", max_size=(1000, 1000), quality=80)
        return ""

    def save_canvas_image(image_data, prefix):
        if image_data is not None:
            img = Image.fromarray(image_data.astype('uint8'), 'RGBA')
            background = Image.new("RGB", img.size, (255, 255, 255))
            background.paste(img, mask=img.split()[3])
            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = os.path.join(UPLOAD_DIR, f"{prefix}_{timestamp}.jpg")
            background.save(filename, "JPEG")
            return filename
        return None

    def generate_handover_pdf(ref_no, car_name, renter_name, travel_dates, checklist, r_sig_path, a_sig_path, affiliate_name, tire_pressure="Standard", preferred_fuel="Unleaded"):
        def safe_text(val):
            return str(val).replace('\n', ' ').replace('\r', '').replace('\u200b', '').encode('latin-1', 'replace').decode('latin-1')

        pdf = FPDF(orientation='P', unit='mm', format='A4')
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        
        renter_name = safe_text((renter_name[:30] + '..') if len(renter_name) > 30 else renter_name)
        affiliate_name = safe_text((affiliate_name[:30] + '..') if len(affiliate_name) > 30 else affiliate_name)
        car_name = safe_text((car_name[:40] + '..') if len(car_name) > 40 else car_name)
        tire_pressure = safe_text(tire_pressure[:30])
        preferred_fuel = safe_text(preferred_fuel[:30])
        
        try:
            pdf.image("logo.png", x=80, y=10, w=50)
            pdf.set_y(45) 
        except Exception: 
            pdf.set_y(20)
            
        pdf.set_font("Helvetica", 'B', 14)
        pdf.cell(190, 10, "DRIVEELITE OFFICIAL HANDOVER RECORD", ln=1, align='C')
        pdf.ln(5)
        
        pdf.set_font("Helvetica", '', 11)
        pdf.cell(190, 8, f"Reference No: {safe_text(ref_no)}", ln=1)
        pdf.cell(190, 8, f"Vehicle: {car_name}", ln=1)
        pdf.cell(190, 8, f"Renter Name: {renter_name}", ln=1)
        pdf.cell(190, 8, f"Travel Dates: {safe_text(travel_dates)}", ln=1)
        pdf.ln(5)
        
        pdf.set_font("Helvetica", 'B', 12)
        pdf.cell(190, 10, "CHECKLIST VERIFICATION:", ln=1)
        pdf.set_font("Helvetica", '', 11)
        pdf.cell(190, 8, f"1. Cash Deposit (Php 5,000): {'YES' if checklist['deposit'] else 'NO'}", ln=1)
        pdf.cell(190, 8, f"2. Fuel Level: {safe_text(checklist['fuel'])}", ln=1)
        pdf.cell(190, 8, f"3. Exterior Inspected: {'YES' if checklist['ext'] else 'NO'}", ln=1)
        pdf.cell(190, 8, f"4. Interior Clean: {'YES' if checklist['int'] else 'NO'}", ln=1)
        pdf.cell(190, 8, f"5. Tools/Spare Tire Verified: {'YES' if checklist['tools'] else 'NO'}", ln=1)
        pdf.ln(5)

        pdf.set_font("Helvetica", 'B', 12)
        pdf.cell(190, 10, "IMPORTANT REMINDERS FOR RENTER:", ln=1)
        pdf.set_font("Helvetica", '', 10)
        
        pdf.set_x(10)
        pdf.multi_cell(0, 6, safe_text(f"1. Tire Pressure: Please maintain the tire pressure at {tire_pressure} to ensure safety and optimal fuel efficiency."))
        pdf.set_x(10)
        pdf.multi_cell(0, 6, safe_text(f"2. Preferred Fuel: This vehicle requires {preferred_fuel}. Please ensure the correct fuel type is used to avoid engine damage charges."))
        pdf.set_x(10)
        pdf.multi_cell(0, 6, "3. Speed Limits & Violations: Strictly adhere to all local traffic rules. Any NCAP camera citations, traffic violations, or fines incurred during the rental period will be charged directly to the renter to protect the vehicle's LTO demerit points.")
        pdf.set_x(10)
        pdf.multi_cell(0, 6, "4. Geographic Limits: Driving is strictly restricted to Mainland Luzon / Regional coverage. Inter-island ferry transport (RoRo) is strictly prohibited unless agreed.")
        
        # --- NEW 5TH RULE FOR RFID ---
        pdf.set_x(10)
        pdf.multi_cell(0, 6, "5. RFID Policy: Renter must estimate and load the RFID appropriately for their total itinerary. Excess RFID load is non-refundable. Failure to cover toll balances will result in a Php 100 penalty + load fee deducted from the deposit.")
        
        pdf.ln(10)
        
        pdf.set_font("Helvetica", 'B', 12)
        pdf.cell(190, 10, "DIGITAL SIGNATORIES:", ln=1)
        y_sig = pdf.get_y() + 2
        if y_sig > 220:
            pdf.add_page()
            y_sig = pdf.get_y() + 2
            
        try:
            if r_sig_path and os.path.exists(r_sig_path):
                pdf.image(r_sig_path, x=30, y=y_sig, w=50)
        except Exception:
            pdf.text(30, y_sig + 10, "[Signature Registered]")
            
        try:
            if a_sig_path and os.path.exists(a_sig_path):
                pdf.image(a_sig_path, x=120, y=y_sig, w=50)
        except Exception:
            pdf.text(120, y_sig + 10, "[Signature Registered]")
        
        pdf.set_y(y_sig + 16) 
        pdf.set_font("Helvetica", 'U', 11)
        pdf.cell(90, 8, renter_name, align='C')
        pdf.cell(90, 8, affiliate_name, align='C', ln=1)
        pdf.set_font("Helvetica", '', 10)
        pdf.cell(90, 5, "Renter", align='C')
        pdf.cell(90, 5, "Affiliate/Host", align='C', ln=1)
        
        pdf_out = pdf.output(dest="S")
        return pdf_out.encode('latin-1') if isinstance(pdf_out, str) else bytes(pdf_out)

    def generate_return_receipt(booking_ref, renter, vehicle, plate, fuel, clean, damage, late, ot_fee, rfid_fee, total_deduct, refund, sig_ret, sig_reta, is_with_driver=False, driver_name=""):
        def safe_text(val):
            return str(val).replace('\n', ' ').replace('\r', '').replace('\u200b', '').encode('latin-1', 'replace').decode('latin-1')

        pdf = FPDF(orientation='P', unit='mm', format='A4')
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        
        renter = safe_text((renter[:25] + '..') if len(renter) > 25 else renter)
        vehicle = safe_text((vehicle[:35] + '..') if len(vehicle) > 35 else vehicle)
        plate = safe_text((plate[:15] + '..') if len(plate) > 15 else plate)
        
        try:
            pdf.image("logo.png", x=80, y=10, w=50)
            pdf.set_y(45) 
        except Exception: 
            pdf.set_y(20)
            
        pdf.set_font("Helvetica", 'B', 16)
        pdf.cell(190, 10, "DRIVEELITE RETURN & SETTLEMENT RECEIPT", ln=1, align='C')
        pdf.set_font("Helvetica", '', 12)
        pdf.cell(190, 10, f"Ref: {safe_text(booking_ref)} | Date: {datetime.date.today()}", ln=1)
        pdf.cell(190, 10, f"Vehicle: {vehicle} ({plate}) | Renter: {renter}", ln=1)
        
        pdf.ln(10)
        pdf.set_font("Helvetica", 'B', 12)
        pdf.cell(190, 10, "SECURITY DEPOSIT DEDUCTIONS:", ln=1)
        pdf.set_font("Helvetica", '', 11)
        
        pdf.cell(190, 8, f"Fuel Replacement: Php {fuel:,.2f}", ln=1)
        pdf.cell(190, 8, f"Cleaning Penalty: Php {clean:,.2f}", ln=1)
        pdf.cell(190, 8, f"Damage Penalty: Php {damage:,.2f}", ln=1)
        pdf.cell(190, 8, f"Net RFID & Toll Deductions: Php {rfid_fee:,.2f}", ln=1)
        pdf.cell(190, 8, f"Late Penalty: Php {late:,.2f}", ln=1)
        
        if is_with_driver and ot_fee > 0:
            pdf.cell(190, 8, f"Driver Extras/OT: Php {ot_fee:,.2f}", ln=1)
            
        pdf.ln(5)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(5)
        
        pdf.set_font("Helvetica", '', 12)
        pdf.cell(190, 8, f"Total Deductions: Php {total_deduct:,.2f}", ln=1)
        pdf.cell(190, 8, f"Less Initial Deposit: (Php 5,000.00)", ln=1)
        pdf.ln(2) 
        
        pdf.set_font("Helvetica", 'B', 12)
        if total_deduct > 5000.0:
            amount_payable = total_deduct - 5000.0
            pdf.cell(190, 10, f"NET PAYABLE TO AFFILIATE: Php {amount_payable:,.2f}", ln=1)
        else:
            pdf.cell(190, 10, f"NET REFUND TO RENTER: Php {refund:,.2f}", ln=1)
            
        current_y = pdf.get_y() + 5
        
        if current_y > 220:
            pdf.add_page()
            current_y = pdf.get_y() + 5
            
        try:
            if sig_ret is not None:
                r_path = save_canvas_image(sig_ret, f"ret_r_{booking_ref}")
                if r_path: pdf.image(r_path, x=30, y=current_y, w=50)
        except Exception: 
            pass
            
        try:
            if sig_reta is not None:
                a_path = save_canvas_image(sig_reta, f"ret_a_{booking_ref}")
                if a_path: pdf.image(a_path, x=120, y=current_y, w=50)
        except Exception: 
            pass
            
        pdf.set_xy(30, current_y + 18)
        pdf.cell(50, 5, "Renter Final Sign-off", align='C')
        pdf.set_xy(120, current_y + 18)
        pdf.cell(50, 5, "Affiliate Final Sign-off", align='C')
        
        pdf.set_y(current_y + 30)
        pdf.set_font("Helvetica", 'I', 9)
        pdf.cell(190, 5, "Legally generated by DriveElite Platform", align='C', ln=1)
        
        pdf_out = pdf.output(dest="S")
        return pdf_out.encode('latin-1') if isinstance(pdf_out, str) else bytes(pdf_out)
    
    def send_pdf_email(to_email, subject, body, pdf_bytes, filename):
        sender_email = 'contact@driveelite.ph'
        app_password = "chcskxti6hc2d7ao"
        
        msg = EmailMessage()
        msg['Subject'] = subject
        msg['From'] = f"DriveElite Admin <{sender_email}>"
        msg['To'] = to_email
        msg.set_content(body)
        
        msg.add_attachment(pdf_bytes, maintype='application', subtype='pdf', filename=filename)
        
        try:
            with smtplib.SMTP_SSL('mail.driveelite.ph', 465) as smtp:
                smtp.login(sender_email, app_password)
                smtp.send_message(msg)
            return True, "Success"
        except Exception as e: 
            return False, str(e)

    # ==========================================
    # 5. LOGIN FLOW
    # ==========================================
    if not st.session_state.get('logged_in') or st.session_state.get('role') != 'AFFILIATE':
        st.markdown("<h2 style='text-align: center;'>💼 AFFILIATE LOGIN</h2>", unsafe_allow_html=True)
        with st.form("login", clear_on_submit=True):
            u = st.text_input("Username")
            p = st.text_input("Password", type="password")
            if st.form_submit_button("LOGIN", use_container_width=True):
                user = pd.read_sql_query("SELECT * FROM platform_users WHERE username=? AND password=? AND role='AFFILIATE'", conn, params=(u, p))
                if not user.empty:
                    if user.iloc[0]['admin_status'] == 'APPROVED':
                        st.session_state.logged_in, st.session_state.username, st.session_state.role = True, u, 'AFFILIATE'
                        st.rerun()
                    else:
                        st.warning("⏳ Account pending Admin approval.")
                else:
                    st.error("❌ Invalid credentials.")
        # --- FORGOT PASSWORD FLOW ---
        role_filter = "AFFILIATE"  # Change to "AFFILIATE" in AFFILIATE_PORTAL.py
        reset_key = f"pwd_reset_{role_filter}"

        with st.expander("🔑 Forgot Password?"):
            if reset_key not in st.session_state:
                fp_email = st.text_input("Enter your registered Email Address", key=f"fp_email_{role_filter}")
                if st.button("Send 6-Digit Reset Code", key=f"fp_send_{role_filter}", use_container_width=True):
                    clean_email = fp_email.strip()
                    user_df = pd.read_sql_query(
                        "SELECT username, full_name, email FROM platform_users WHERE LOWER(TRIM(email)) = LOWER(?) AND role = ?",
                        conn, params=(clean_email, role_filter)
                    )
                    if user_df.empty:
                        st.error("❌ No account found with that email address.")
                    else:
                        u_row = user_df.iloc[0]
                        otp_code = str(random.randint(100000, 999999))
                        st.session_state[reset_key] = {
                            "username": u_row["username"],
                            "email": u_row["email"],
                            "code": otp_code,
                            "expires": time.time() + 900  # 15 minutes
                        }
                        try:
                            send_alert_email(
                                to_email=u_row["email"],
                                subject="🔑 DriveElite: Password Reset Code",
                                body=(
                                    f"Hello {u_row['full_name']},\n\n"
                                    f"Your password reset code is: {otp_code}\n\n"
                                    f"Username: {u_row['username']}\n"
                                    f"This code expires in 15 minutes. If you did not request this, you can ignore this email."
                                )
                            )
                            st.success(f"✅ Reset code sent to {u_row['email']}! Check your inbox or spam folder.")
                            time.sleep(1)
                            st.rerun()
                        except Exception as e:
                            st.session_state.pop(reset_key, None)
                            st.error(f"⚠️ Could not send reset email: {e}")
            else:
                r_data = st.session_state[reset_key]
                st.info(f"Enter the 6-digit code sent to **{r_data['email']}** (Username: `{r_data['username']}`).")
                entered_code = st.text_input("6-Digit Code", key=f"fp_code_{role_filter}")
                new_pw = st.text_input("New Password", type="password", key=f"fp_pw1_{role_filter}")
                confirm_pw = st.text_input("Confirm New Password", type="password", key=f"fp_pw2_{role_filter}")

                c_res1, c_res2 = st.columns(2)
                if c_res1.button("✅ Update Password", key=f"fp_save_{role_filter}", type="primary", use_container_width=True):
                    if time.time() > r_data["expires"]:
                        st.error("⏳ Code expired. Please request a new one.")
                        st.session_state.pop(reset_key, None)
                    elif entered_code.strip() != r_data["code"]:
                        st.error("❌ Invalid reset code.")
                    elif len(new_pw) < 6:
                        st.error("❌ Password must be at least 6 characters.")
                    elif new_pw != confirm_pw:
                        st.error("❌ Passwords do not match.")
                    else:
                        conn.execute("UPDATE platform_users SET password = ? WHERE username = ?", (new_pw, r_data["username"]))
                        conn.commit()
                        st.session_state.pop(reset_key, None)
                        st.success("✅ Password updated! You can now log in above.")
                        time.sleep(1.5)
                        st.rerun()

                if c_res2.button("Cancel", key=f"fp_cancel_{role_filter}", use_container_width=True):
                    st.session_state.pop(reset_key, None)
                    st.rerun()
        st.stop()

    aff_info = pd.read_sql_query("SELECT full_name FROM platform_users WHERE username=?", conn, params=(st.session_state.username,))
    affiliate_full_name = aff_info.iloc[0]['full_name'] if not aff_info.empty else st.session_state.username

    # --- HEADER ---
    st.markdown("<h1 style='text-align: center;'>💼 AFFILIATE COMMAND CENTER</h1>", unsafe_allow_html=True)
    top_col1, top_col2 = st.columns([5, 1])
    with top_col2:
        if st.button("🔒 LOGOUT", use_container_width=True):
            st.session_state.clear()
            st.rerun()
    st.divider()

    # ==========================================
    # 📢 STATIC BROADCAST BANNER
    # ==========================================
    try:
        promo_df = pd.read_sql_query(
            "SELECT title, message FROM admin_promos WHERE active = 1 AND UPPER(TRIM(target)) IN ('AFFILIATE', 'AFFILIATES', 'ALL USERS', 'ALL') ORDER BY id DESC LIMIT 1",
            conn
        )
        
        if not promo_df.empty:
            title = promo_df.iloc[0]['title']
            msg = promo_df.iloc[0]['message']
            
            st.markdown(f"""
                <style>
                .broadcast-box {{ 
                    padding: 25px 20px; 
                    background-color: #2563EB; 
                    color: white; 
                    border-radius: 12px; 
                    margin-bottom: 25px; 
                    text-align: center; 
                    font-size: 22px; 
                    display: flex; 
                    flex-direction: row;
                    justify-content: center;
                    align-items: center;
                    flex-wrap: wrap; 
                    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
                    border: 1px solid rgba(255, 255, 255, 0.15); 
                }}
                .broadcast-title {{
                    font-weight: 900;
                    margin-right: 12px;
                    letter-spacing: 0.5px;
                }}
                </style>
                <div class="broadcast-box">
                    <span class="broadcast-title">📢 {title}:</span> 
                    <span>{msg}</span>
                </div>
            """, unsafe_allow_html=True)
    except Exception: pass 

    # ==========================================
    # 6. TABS
    # ==========================================
    tabs = st.tabs(["BOOKINGS & HANDOVER", "MY ASSETS", "ADD ASSET", "ADD DRIVER", "PROFILE & BANK", "REVIEWS"])

    with tabs[0]: 
        st.header("📦 Active Bookings & Handovers")
        st.write("Review distance requests, chat with renters, and log your handovers.")
        
        try:
            my_bookings = load_affiliate_bookings(st.session_state.username)
            
            if my_bookings.empty:
                st.info("You have no active bookings right now. Ensure your vehicles are marked 'AVAILABLE'.")
            else:
                for _, b in my_bookings.iterrows():
                    b_ref_display = f"#{b['booking_ref']}" if pd.notnull(b.get('booking_ref')) else f"DRV-{b['id']:05d}"
                    vehicle_info = f"{str(b['pickup_time'])[:16]} | {b['make']} {b['model']} ({b['plate']})"
                    
                    # ------------------------------------------------------------------
                    # 1. PENDING APPROVAL (Host Distance Review Stage)
                    # ------------------------------------------------------------------
                    if b['status'] == 'PENDING_APPROVAL':
                        with st.container(border=True):
                            st.markdown(f"### ⏳ Action Required: Distance Review for Ref: {b_ref_display}")
                            st.write(f"**Vehicle:** {b['make']} {b['model']} ({b['plate']}) | **Renter:** {b['renter_name']}")
                                                                        
                            p_fee = float(b.get('delivery_fee', 0.0))
                            r_fee = float(b.get('return_fee', 0.0))
                            
                            # Safely format dates for display
                            p_time_str = str(b.get('pickup_time'))[:16]
                            r_time_str = str(b.get('return_time'))[:16]
                                                                        
                            st.markdown(f"""
                            <div style="background-color: #FEF3C7; border: 1px solid #F59E0B; padding: 15px; border-radius: 8px; margin-bottom: 15px;">
                                <b>Requested Handover Locations & Logistics:</b><br>
                                📅 <b>Schedule:</b> {p_time_str} to {r_time_str}<br>
                                🛫 <b>1st Leg (Pickup):</b> {b.get('pickup_loc', 'N/A')} (Leg Fee: ₱{p_fee:,.2f})<br>
                                🛬 <b>2nd Leg (Return):</b> {b.get('return_loc', 'N/A')} (Leg Fee: ₱{r_fee:,.2f})<br>
                                🛣️ <b>Route/Destination:</b> {b.get('destination', 'N/A')}<br>
                                💰 <b>Total Online Payment (Inc. Logistics):</b> ₱{b['amount']:,.2f}
                            </div>
                            """, unsafe_allow_html=True)
                            
                            # Chat for distance negotiation before approval
                            b_ref_str = str(b['booking_ref'])
                            
                            
                            r_phone = b.get('renter_contact', '')
                            if r_phone:
                                # REMOVED the visible phone number from the button text
                                st.markdown(f'<a href="tel:{r_phone}"><button style="width:100%; background-color:#10B981; color:white; border:none; padding:8px; border-radius:8px; font-weight:bold; cursor:pointer; margin-bottom:10px; box-shadow: 0 4px 6px rgba(16, 185, 129, 0.2);">📞 Call for Urgent Negotiation</button></a>', unsafe_allow_html=True)

                            with st.expander("💬 Chat & Negotiate Distance with Renter", expanded=True):
                                chat_win = st.container(height=200, border=True)
                                with chat_win:
                                    try:
                                        msgs = pd.read_sql_query("SELECT * FROM chat_messages WHERE booking_ref = ? AND receiver_username != 'ADMIN' ORDER BY timestamp ASC", conn, params=(b_ref_str,))
                                        if msgs.empty:
                                            st.info("👋 Use this chat to discuss pickup/return distance or delivery terms with the renter.")
                                        else:
                                            for _, m in msgs.iterrows():
                                                if m['sender_username'] == st.session_state.username:
                                                    st.markdown(f"<div style='text-align:right; color:#2563EB;'><b>You:</b> {m['message_text']}</div>", unsafe_allow_html=True)
                                                else:
                                                    st.markdown(f"<div style='text-align:left; color:#334155;'><b>@{m['sender_username']}:</b> {m['message_text']}</div>", unsafe_allow_html=True)
                                    except: pass
                                
                                input_key_app = f"chat_app_input_{b_ref_str}"
                                clear_flag_app = f"clear_{input_key_app}"
                                if st.session_state.pop(clear_flag_app, False) or input_key_app not in st.session_state:
                                    st.session_state[input_key_app] = ""

                                c_msg, c_btn = st.columns([4, 1])
                                chat_txt = c_msg.text_input("Reply", key=input_key_app, label_visibility="collapsed", placeholder="Type message to renter...")
                                if c_btn.button("Send", key=f"send_app_{b_ref_str}", type="primary", use_container_width=True):
                                    if chat_txt.strip():
                                        conn.execute("INSERT INTO chat_messages (booking_ref, sender_username, receiver_username, message_text) VALUES (?, ?, ?, ?)",
                                                     (b_ref_str, st.session_state.username, b['renter_username'], chat_txt.strip()))
                                        conn.commit()
                                        
                                        # Instant email notification to renter
                                        try:
                                            if b['renter_email']:
                                                send_alert_email(b['renter_email'], f"💬 DriveElite: Message from Host regarding #{b_ref_str}", f"Hello {b['renter_name']},\n\nYour host sent a message regarding booking #{b_ref_str}:\n\n\"{chat_txt.strip()}\"\n\nLog in to your renter portal to reply.")
                                        except: pass
                                        st.session_state[clear_flag_app] = True
                                        st.rerun()

                            col_app, col_rej = st.columns(2)
                            if col_app.button("✅ APPROVE DISTANCE & ENABLE PAYMENT", key=f"app_dist_{b['id']}", use_container_width=True):
                                conn.execute("UPDATE bookings SET status = 'APPROVED_BY_HOST' WHERE id = ?", (b['id'],))
                                conn.commit()

                                # --- EMAIL NOTIFICATION: BOOKING APPROVED ---
                                try:
                                    if b.get('renter_email'):
                                        send_alert_email(
                                            to_email=b['renter_email'],
                                            subject=f"✅ DriveElite: Booking Approved! Proceed to Payment ({b_ref_display})",
                                            body=(
                                                f"Hello {b['renter_name']},\n\n"
                                                f"Great news! Your host has approved your booking request for the {b['make']} {b['model']} ({b['plate']}).\n\n"
                                                f"Ref: {b_ref_display}\n"
                                                f"Dates: {p_time_str} to {r_time_str}\n"
                                                f"Amount Due: PHP {float(b['amount']):,.2f}\n\n"
                                                f"Please log in to your Renter Portal -> My Bookings -> Approved & Active to complete your payment and upload your receipt."
                                            )
                                        )
                                except Exception as e:
                                    print(f"Approval email error: {e}")

                                st.success("✅ Distance approved! Renter has been notified to proceed to payment.")
                                time.sleep(1)
                                st.rerun()
                            if col_rej.button("❌ REJECT BOOKING", key=f"rej_dist_{b['id']}", use_container_width=True):
                                conn.execute("UPDATE bookings SET status = 'REJECTED' WHERE id = ?", (b['id'],))
                                conn.commit()

                                # --- EMAIL NOTIFICATION: BOOKING REJECTED ---
                                try:
                                    if b.get('renter_email'):
                                        send_alert_email(
                                            to_email=b['renter_email'],
                                            subject=f"❌ DriveElite: Booking Request Declined ({b_ref_display})",
                                            body=(
                                                f"Hello {b['renter_name']},\n\n"
                                                f"Unfortunately, the host could not accommodate your booking request for the {b['make']} {b['model']} ({b_ref_display}) on your selected dates/locations.\n\n"
                                                f"Please log in to the DriveElite Showroom to select another available vehicle."
                                            )
                                        )
                                except Exception as e:
                                    print(f"Rejection email error: {e}")

                                st.warning("Booking request rejected and renter notified.")
                                time.sleep(1)
                                st.rerun()
                    # ------------------------------------------------------------------
                    # 2. PENDING / VERIFYING / APPROVED_BY_HOST (Awaiting Payment / Verification)
                    # ------------------------------------------------------------------
                    elif b['status'] in ['PENDING', 'VERIFYING', 'APPROVED_BY_HOST']:
                        with st.container(border=True):
                            c_icon, c_info = st.columns([1, 15])
                            with c_icon: st.markdown("<h2>⏳</h2>", unsafe_allow_html=True)
                            with c_info:
                                st.write(f"**Ref: {b_ref_display}** | {vehicle_info}")
                                if b['status'] == 'APPROVED_BY_HOST':
                                    st.warning("🔒 **AWAITING RENTER PAYMENT.** You approved the distance; waiting for renter to complete payment.")
                                elif b['status'] == 'PENDING':
                                    st.warning("🔒 **AWAITING RENTER PAYMENT.** Renter reserved dates but hasn't uploaded a receipt yet.")
                                elif b['status'] == 'VERIFYING':
                                    with st.container(border=True):
                                        st.markdown(f"### 🛡️ Payment Verification in Progress (Ref: {b_ref_display})")
                                        st.write(f"**Vehicle:** {b['make']} {b['model']} | **Renter:** {b['renter_name']}")
                                        st.info("⏳ The renter has submitted their payment receipt. The platform Admin is currently verifying the funds. **You do not need to do anything yet.** You will be notified to prepare for handover once the Admin secures the payment and changes this booking to CONFIRMED.")

                    # ------------------------------------------------------------------
                    # 3. CONFIRMED / ONGOING (Handover & Active Trip Stages)
                    # ------------------------------------------------------------------
                    elif b['status'] in ['CONFIRMED', 'ONGOING']:
                        exp_title = f"🚙 [{b['status']}] Ref: {b_ref_display} | {vehicle_info}"
                            
                        with st.expander(exp_title, expanded=True):
                            if b['status'] == 'CONFIRMED':
                                st.success("✅ **PAYMENT VERIFIED BY ADMIN.** Funds are secured. You may now proceed with the official digital handover.")
                    
                            with st.container(border=True):
                                p_dt = pd.to_datetime(b['pickup_time'])
                                r_dt = pd.to_datetime(b['return_time'])
                                days_count = max(1, (r_dt - p_dt).days) 
                                
                                active_markup = r_markup if days_count >= 7 else 0.0
                                base_est = b['amount'] / (1 + active_markup)
                                affiliate_gross = base_est * a_share_pct
                                ewt_val = affiliate_gross * 0.01
                                net_payout = affiliate_gross - ewt_val
                                
                                c_earn1, c_earn2, c_earn3 = st.columns(3)
                                c_earn1.metric("Total Rental", f"Php{b['amount']:,.2f}")
                                c_earn2.metric("Your Gross", f"Php{affiliate_gross:,.2f}")
                                c_earn3.metric("Net Payout", f"Php{net_payout:,.2f}")
                                
                                if active_markup == 0:
                                    st.info("💡 **7-Day Rule:** Platform fee was waived for this short trip.")
                            st.divider()
                            
                            st.markdown("### 🗺️ Trip Coordinates")
                            
                            col_pickup, col_return = st.columns(2)
                            
                            with col_pickup:
                                st.markdown(f"""
                                <div style="background-color: rgba(250, 250, 250, 0.1); padding: 15px; border-radius: 8px; border-left: 5px solid #2E7D32;">
                                    <strong style="font-size: 1.1em;">🛫 PICKUP DETAILS</strong><br><br>
                                    📅 <b>Date & Time:</b> {str(b.get('pickup_time'))[:16]}<br>
                                    📍 <b>Location:</b> {b.get('pickup_loc', 'N/A')}
                                </div>
                                """, unsafe_allow_html=True)
                            
                            with col_return:
                                st.markdown(f"""
                                <div style="background-color: rgba(250, 250, 250, 0.1); padding: 15px; border-radius: 8px; border-left: 5px solid #C62828;">
                                    <strong style="font-size: 1.1em;">🛬 RETURN DETAILS</strong><br><br>
                                    📅 <b>Date & Time:</b> {str(b.get('return_time'))[:16]}<br>
                                    📍 <b>Location:</b> {b.get('return_loc', 'N/A')}
                                </div>
                                """, unsafe_allow_html=True)
                            
                            st.write("") 
                            
                            col_dest, col_renter, col_type = st.columns([2, 1, 1])
                            
                            with col_dest:
                                dest = b.get('destination', 'Not Specified')
                                st.info(f"🛣️ **Declared Route/Destination:** {dest}")
                                
                            with col_renter:
                                st.success(f"👤 **Renter:** {b.get('renter_name', 'Verified')}")
                                
                            with col_type:
                                if b.get('is_with_driver', 0) == 1:
                                    st.warning("🧑‍✈️ **WITH DRIVER**")
                                else:
                                    st.info("🚗 **SELF-DRIVE**")
                                    
                            st.divider()

                            # --- CHAT INTERFACE ---
                            b_ref_str = str(b['booking_ref'])
                            
                            
                            c_title, c_call, c_refresh = st.columns([2, 1, 1])
                            
                            with c_title:
                                st.markdown("#### 💬 Message the Renter")
                                
                            with c_call:
                                r_phone = b.get('renter_contact', '')
                                if r_phone:
                                    # ONLY shows the icon and label
                                    st.markdown(f'<a href="tel:{r_phone}"><button style="width:100%; background-color:#10B981; color:white; border:none; padding:10px; border-radius:8px; font-weight:bold; cursor:pointer; box-shadow: 0 4px 6px rgba(16, 185, 129, 0.2);">📞 Call Renter</button></a>', unsafe_allow_html=True)
                                    
                            with c_refresh:
                                if st.button("🔄 Refresh", key=f"sync_affiliate_{b_ref_str}", use_container_width=True):
                                    st.rerun()
                            
                            chat_win = st.container(height=450, border=True)
                            with chat_win:
                                try:
                                    msgs = pd.read_sql_query("SELECT * FROM chat_messages WHERE booking_ref = ? AND receiver_username != 'ADMIN' ORDER BY timestamp ASC", conn, params=(b_ref_str,))
                                    
                                    if msgs.empty:
                                        st.info("👋 Chat is empty. Say hello to start coordinating your trip!")
                                    else:
                                        for _, m in msgs.iterrows():
                                            if m['sender_username'] == st.session_state.username:
                                                st.markdown(f"""
                                                <div style="display: flex; justify-content: flex-end; margin-bottom: 5px;">
                                                    <div style="background-color: #2c8c80; color: white; padding: 12px 16px; border-radius: 20px 20px 4px 20px; max-width: 75%; box-shadow: 1px 2px 5px rgba(0,0,0,0.2);">
                                                        {m['message_text']}
                                                    </div>
                                                </div>
                                                """, unsafe_allow_html=True)
                                                if m.get('image_path') and os.path.exists(m['image_path']): 
                                                    c_space, c_img = st.columns([2, 1])
                                                    with c_img: st.image(m['image_path'], use_container_width=True)
                                            else:
                                                st.markdown(f"""
                                                <div style="display: flex; justify-content: flex-start; margin-bottom: 5px;">
                                                    <div style="background-color: #2b2b2b; color: white; padding: 12px 16px; border-radius: 20px 20px 20px 4px; max-width: 75%; border: 1px solid #444; box-shadow: 1px 2px 5px rgba(0,0,0,0.2);">
                                                        <div class="sender-tag">@{m['sender_username']}</div>
                                                        {m['message_text']}
                                                    </div>
                                                </div>
                                                """, unsafe_allow_html=True)
                                                if m.get('image_path') and os.path.exists(m['image_path']): 
                                                    c_img, c_space = st.columns([1, 2])
                                                    with c_img: st.image(m['image_path'], use_container_width=True)

                                    st.markdown(f'<div id="chat_anchor_{b_ref_str}" style="height: 1px; margin-top: 10px;"></div>', unsafe_allow_html=True)
                                except Exception: 
                                    st.error("Could not load chat history.")

                            # --- BULLETPROOF CHAT INPUT ---
                            input_key = f"chat_input_{b_ref_str}"
                            clear_flag = f"clear_{input_key}"
                            if st.session_state.pop(clear_flag, False) or input_key not in st.session_state:
                                st.session_state[input_key] = ""
                                
                            current_text = st.session_state[input_key]

                            c_msg, c_btn = st.columns([4, 1])
                            with c_msg: 
                                chat_text = st.text_input("Reply", key=input_key, placeholder="Type message and press Enter...", label_visibility="collapsed")
                                
                            with st.expander("📎 Attach Photo(s)", expanded=False):
                                a_img = st.file_uploader("Upload images here", type=['jpg','png','jpeg'], accept_multiple_files=True, key=f"a_img_{b_ref_str}", label_visibility="collapsed")

                            with c_btn:
                                submitted = st.button("Send", use_container_width=True, key=f"send_btn_{b_ref_str}", type="primary")

                            if submitted:
                                final_text = chat_text.strip() if chat_text.strip() else current_text.strip()
                                has_text = bool(final_text)
                                has_imgs = bool(a_img and len(a_img) > 0)
                                
                                if has_text or has_imgs:
                                    try:
                                        if has_imgs:
                                            for idx, img_file in enumerate(a_img):
                                                path = save_chat_image(img_file, b_ref_str)
                                                text_to_save = final_text if idx == 0 else ""
                                                if idx == 0 and not has_text: text_to_save = "📸 Sent a photo."
                                                conn.execute("INSERT INTO chat_messages (booking_ref, sender_username, receiver_username, message_text, image_path) VALUES (?, ?, ?, ?, ?)", 
                                                             (b_ref_str, st.session_state.username, b['renter_username'], text_to_save, path))
                                        else:
                                            conn.execute("INSERT INTO chat_messages (booking_ref, sender_username, receiver_username, message_text, image_path) VALUES (?, ?, ?, ?, ?)", 
                                                         (b_ref_str, st.session_state.username, b['renter_username'], final_text, ""))
                                        
                                        try:
                                            if b['renter_email']:
                                                send_alert_email(b['renter_email'], f"💬 DriveElite: New message from Host (#{b_ref_str})", f"Hello {b['renter_name']},\n\nHost sent a message regarding booking #{b_ref_str}:\n\n\"{final_text}\"")
                                        except: pass

                                        conn.commit()
                                        st.session_state[clear_flag] = True
                                        st.rerun()
                                    except Exception as e:
                                        st.warning(f" ⚠️ **DATABASE ERROR:** {str(e)}")
                                        
                            st.divider()

                            # --- WORKFLOW: HANDOVER VS SETTLEMENT ---
                            if b['status'] == 'CONFIRMED':
                                st.info(" ℹ️ **ACTION REQUIRED:** Complete the Digital Handover with the Renter present.")
                                with st.expander("📋 Official Handover & Photo Evidence", expanded=True):
                                    
                                    with st.container(border=True): 
                                        st.write("### 1. Vehicle Checklist")
                                        c1, c2 = st.columns(2)
                                        
                                        with c1:
                                            c_fuel = st.selectbox("Current Fuel Level", ["Full (Required)", "3/4", "1/2", "1/4", "Empty"], key=f"fuel_{b['id']}")
                                            c_deposit = st.checkbox("Php5,000 Cash Deposit Received", value=False, key=f"dep_{b['id']}")
                                            c_aircon = st.checkbox("❄️ Aircon Confirmed (Cold & Working)", value=True, key=f"aircon_{b['id']}")
                                        
                                        with c2:
                                            c_ext = st.checkbox("Exterior inspected (No new damage)", value=True, key=f"ext_{b['id']}")
                                            c_int = st.checkbox("Interior is clean/odor-free", value=True, key=f"int_{b['id']}")
                                            c_tools = st.checkbox("Tools/Spare tire verified", value=True, key=f"tools_{b['id']}")
                                            c_rfid = st.checkbox("💳 RFID Handover (Advised Renter: Over-load is non-refundable. Under-load incurs ₱100 fine)", value=True, key=f"rfid_{b['id']}")
                                        
                                        st.write("### 📸 2. Photo Evidence (Min. 6)")
                                        st.caption("Tap below to upload from your gallery or use your phone's camera.")
                                        h_photos = st.file_uploader("Upload Handover Photos", type=['jpg','png','jpeg'], accept_multiple_files=True, key=f"gal_{b['id']}")

                                        st.divider()
                                        st.write("### 🖋️ 3. Dual Digital Signatures")
                                        
                                        # --- Renter Handover Signature ---
                                        st.markdown(f"<u><b>{b['renter_name']}</b></u><br><small>Renter Signature</small>", unsafe_allow_html=True)
                                        if f"clr_sr_{b['id']}" not in st.session_state: 
                                            st.session_state[f"clr_sr_{b['id']}"] = 0
                                        s_r = st_canvas(
                                            stroke_width=3, 
                                            stroke_color="#000000", 
                                            background_color="#FFFFFF", 
                                            height=140, 
                                            width=350, 
                                            key=f"sr_canvas_{b['id']}_{st.session_state[f'clr_sr_{b['id']}']}"
                                        )
                                        if st.button("Clear Renter Pad", use_container_width=True, key=f"btn_clr_r_{b['id']}"): 
                                            st.session_state[f"clr_sr_{b['id']}"] += 1
                                            st.rerun()

                                        st.divider()

                                        # --- Affiliate Handover Signature ---
                                        st.markdown(f"<u><b>{affiliate_full_name}</b></u><br><small>Affiliate/Host Signature</small>", unsafe_allow_html=True)
                                        if f"clr_sa_{b['id']}" not in st.session_state: 
                                            st.session_state[f"clr_sa_{b['id']}"] = 0
                                        s_a = st_canvas(
                                            stroke_width=3, 
                                            stroke_color="#000000", 
                                            background_color="#FFFFFF", 
                                            height=140, 
                                            width=350, 
                                            key=f"sa_canvas_{b['id']}_{st.session_state[f'clr_sa_{b['id']}']}"
                                        )
                                        if st.button("Clear Host Pad", use_container_width=True, key=f"btn_clr_h_{b['id']}"): 
                                            st.session_state[f"clr_sa_{b['id']}"] += 1
                                            st.rerun()
                                        
                                        st.write("")
                                        submit_dispatch = st.button("🚀 FINAL LOG HANDOVER & DISPATCH", type="primary", use_container_width=True, key=f"btn_disp_{b['id']}")

                                        if submit_dispatch:
                                            has_sr = s_r.image_data is not None and len(s_r.json_data.get("objects", [])) > 0
                                            has_sa = s_a.image_data is not None and len(s_a.json_data.get("objects", [])) > 0
                                            
                                            if not h_photos or len(h_photos) < 6:
                                                st.error("❌ DISPATCH BLOCKED: You must upload at least 6 photos of the vehicle condition.")
                                            elif not c_deposit:
                                                st.error("❌ DISPATCH BLOCKED: You must verify receipt of the 5,000 Php Cash Deposit.")
                                            elif not (has_sr and has_sa):
                                                st.error("❌ DISPATCH BLOCKED: Both parties must sign on the digital pads.")
                                            else:
                                                r_sig_path = save_canvas_image(s_r.image_data, f"sig_r_{b['booking_ref']}")
                                                a_sig_path = save_canvas_image(s_a.image_data, f"sig_a_{b['booking_ref']}")
                                                
                                                chk_data = {'fuel': c_fuel, 'ext': c_ext, 'int': c_int, 'tools': c_tools, 'deposit': c_deposit}
                                                travel_dates = f"{str(b.get('pickup_time'))[:10]} to {str(b.get('return_time'))[:10]}"
                                                
                                                with st.spinner("Building Handover Record..."):
                                                    pdf_bytes = generate_handover_pdf(b['booking_ref'], f"{b['make']} {b['model']} ({b['plate']})", b['renter_name'], travel_dates, chk_data, r_sig_path, a_sig_path, affiliate_full_name)
                                                    
                                                    pdf_filepath = os.path.join(UPLOAD_DIR, f"Handover_{b['booking_ref']}.pdf")
                                                    with open(pdf_filepath, "wb") as f: f.write(pdf_bytes)
                                                    
                                                    photo_paths = [save_file(img) for img in h_photos]
                                                    photo_string = ",".join(filter(None, photo_paths))
                                                    
                                                    conn.execute("""
                                                        UPDATE bookings 
                                                        SET status = 'ONGOING', handover_photos = ?, handover_sig_renter = ?, handover_sig_affiliate = ? 
                                                        WHERE id = ?
                                                    """, (photo_string, r_sig_path, a_sig_path, b['id']))
                                                    conn.commit()
                                                    
                                                    aff_data = pd.read_sql_query("SELECT email FROM platform_users WHERE username=?", conn, params=(st.session_state.username,))
                                                    aff_email = aff_data.iloc[0]['email'] if not aff_data.empty else None
                                                    
                                                    if b['renter_email']:
                                                        r_success, r_err = send_pdf_email(
                                                            to_email=b['renter_email'], 
                                                            subject=f"DriveElite: Digital Handover Record (#{b['booking_ref']})", 
                                                            body="Attached is the official digital handover record with checklists and signatures. Please drive safely!", 
                                                            pdf_bytes=pdf_bytes, 
                                                            filename=f"Handover_{b['booking_ref']}.pdf"
                                                        )
                                                        if not r_success: 
                                                            st.warning(f"⚠️ Renter Email Delayed: {r_err}")
                                                    
                                                    if aff_email:
                                                        a_success, a_err = send_pdf_email(
                                                            to_email=aff_email, 
                                                            subject=f"✅ DriveElite: Handover Complete (#{b['booking_ref']})", 
                                                            body="Attached is your copy of the official digital handover record. The trip is now ONGOING.", 
                                                            pdf_bytes=pdf_bytes, 
                                                            filename=f"Handover_{b['booking_ref']}.pdf"
                                                        )
                                                        if not a_success: 
                                                            st.warning(f"⚠️ Affiliate Email Delayed: {a_err}")
                                                    
                                                    st.success("✅ Handover Secured! PDF copies dispatched to both parties.")
                                                    time.sleep(3)
                                                    st.rerun()

                            elif b['status'] == 'ONGOING':
                                st.warning("⏱️ This trip is currently active. Coordinate the return below.")
                                
                                pdf_filepath = os.path.join(UPLOAD_DIR, f"Handover_{b['booking_ref']}.pdf")
                                if os.path.exists(pdf_filepath):
                                    with open(pdf_filepath, "rb") as pdf_file:
                                        st.download_button("📄 DOWNLOAD SIGNED HANDOVER PDF", data=pdf_file.read(), file_name=f"Handover_{b['booking_ref']}.pdf", mime="application/pdf", type="secondary", use_container_width=True, key=f"dl_handover_{b['id']}")
                                
                                if b.get('handover_photos'):
                                    with st.expander("📸 VIEW ORIGINAL HANDOVER PHOTOS (BEFORE TRIP)", expanded=False):
                                        st.write("Compare these original photos to the current condition of the vehicle.")
                                        h_paths = str(b['handover_photos']).split(",")
                                        h_cols = st.columns(3) 
                                        for idx, img_path in enumerate(h_paths):
                                            clean_path = img_path.strip()
                                            if clean_path and os.path.exists(clean_path):
                                                with h_cols[idx % 3]:
                                                    st.image(clean_path, use_container_width=True, caption=f"Original Photo {idx+1}")
                                st.divider()

                                st.write("#### 🛠️ Final Settlement Details")
                                st.caption("ℹ️ **Security Deposit & Location Adjustments Policy:** If pickup/return locations were modified after payment to a further distance, add the incremental fee here. Shorter distance changes require no adjustment.")
                                
                                settlement_type = st.radio("Trip Type:", ["Self-Drive", "With Driver"], key=f"type_{b['id']}", horizontal=True)
                                
                                with st.container(border=True):
                                    c1, c2 = st.columns(2)
                                    
                                    with c1:
                                        st.write("##### Renter Expenses")
                                        l_hrs = st.number_input("Vehicle Late Return (Hours)", min_value=0, step=1, key=f"l_hrs_{b['id']}")
                                        st.caption("Standard penalty for the car (Php 300/hr)")
                                        late_fee = l_hrs * 300.0
                                        
                                        fuel_cost = st.number_input("Refuel Penalty (Php)", min_value=0.0, step=100.0, key=f"f_cost_{b['id']}")
                                        cleaning_fee = st.number_input("Car Wash / Heavy Soiling Fine (Php)", value=0.0, step=500.0, key=f"c_fine_{b['id']}")
                                        
                                        st.markdown("<hr style='margin:10px 0;'>", unsafe_allow_html=True)
                                        st.write("##### 🛣️ Tolls & RFID Deductions")
                                        st.caption("Excess load is non-refundable. Unpaid tolls incur ₱100 fine + load fee.")
                                        rfid_shortfall = st.number_input("Unpaid Toll Balance / Load Needed (Php)", min_value=0.0, step=50.0, value=0.0, key=f"r_short_{b['id']}")
                                        rfid_load_fee = st.number_input("Convenience/Load Fee (Php)", min_value=0.0, step=10.0, value=0.0, key=f"r_load_fee_{b['id']}")
                                        rfid_penalty = st.checkbox("Apply ₱100 fine (Failure to load enough)", key=f"r_pen_{b['id']}")

                                    with c2:
                                        st.write("##### Driver/Owner Liabilities & Adjustments")
                                        damage_fee = 0.0
                                        img_damage = None
                                        
                                        if settlement_type == "Self-Drive":
                                            d_ok = st.checkbox("No Damage Found", value=True, key=f"d_{b['id']}")
                                            if not d_ok:
                                                st.warning("⚠️ **Damage Matrix:** ₱4,000 per panel repainted OR ₱1,500 per panel for Paintless Dent Repair (PDR).")
                                                img_damage = st.file_uploader("Upload Damage Photos", type=['jpg','png','jpeg'], accept_multiple_files=True, key=f"p_dam_{b['id']}")
                                                if img_damage:
                                                    d_cols = st.columns(3)
                                                    for idx, dmg_file in enumerate(img_damage):
                                                        with d_cols[idx % 3]:
                                                            st.image(dmg_file, use_container_width=True)
                                                            
                                                p_repaint = st.number_input("Panels to Repaint (₱4k/each)", min_value=0, step=1, key=f"p_rep_{b['id']}")
                                                p_pdr = st.number_input("Panels for PDR (₱1.5k/each)", min_value=0, step=1, key=f"p_pdr_{b['id']}")
                                                custom_damage = st.number_input("Other Damage Fees (Php)", min_value=0.0, step=500.0, key=f"d_est_{b['id']}")
                                                
                                                damage_fee = (p_repaint * 4000.0) + (p_pdr * 1500.0) + custom_damage
                                                st.markdown(f"**Total Damage Assessed:** <span style='color:#DC2626;'>₱{damage_fee:,.2f}</span>", unsafe_allow_html=True)
                                        else:
                                            st.info("🛡️ **With Driver Mode:** The Driver is responsible for the vehicle. Damage liability is waived for the Renter.")
                                        
                                        driver_extras = 0.0
                                        if settlement_type == "With Driver":
                                            st.write("--- 🧑‍✈️ Driver Allowances & Extras ---")
                                            driver_ot_hrs = st.number_input("Driver Overtime (Hours)", min_value=0, step=1, key=f"ot_hrs_{b['id']}")
                                            st.caption("Extra pay for the driver's labor (Php 200/hr)")
                                            ot_fee = driver_ot_hrs * 200.0
                                            
                                            p_fee = st.number_input("Parking Fees (Php)", min_value=0.0, step=20.0, key=f"park_{b['id']}")
                                            n_diff = st.number_input("Night Differential (Php)", min_value=0.0, step=100.0, key=f"ndiff_{b['id']}")
                                            m_allow = st.number_input("Meal Allowance (Php)", min_value=0.0, step=50.0, key=f"meal_{b['id']}")
                                            l_allow = st.number_input("Lodging Allowance (Php)", min_value=0.0, step=100.0, key=f"lodge_{b['id']}")
                                            
                                            driver_extras = ot_fee + p_fee + n_diff + m_allow + l_allow

                                # Master Calculation
                                fine_amount = 100.0 if rfid_penalty else 0.0
                                rfid_fee = rfid_shortfall + rfid_load_fee + fine_amount
                                
                                total_deduct = late_fee + fuel_cost + cleaning_fee + damage_fee + rfid_fee + driver_extras
                                refund_amount = max(0, 5000.0 - total_deduct)
                                
                                st.markdown(f"""
                                <div style='background-color: rgba(128, 128, 128, 0.1); padding: 15px; border-radius: 8px; border: 1px solid rgba(128, 128, 128, 0.3); margin-bottom: 10px; margin-top: 15px;'>
                                    <b style='color: #e74c3c;'>Total Deductions:</b> Php{total_deduct:,.2f}<br>
                                    <b style='color: #27ae60;'>Deposit Held:</b> Php5,000.00
                                </div>
                                """, unsafe_allow_html=True)
                                
                                if total_deduct > 5000.0: 
                                    st.error(f"⚠️ RENTER OWES EXTRA: Php{(total_deduct - 5000.0):,.2f}. (Deducted or collected from Renter).")
                                else: 
                                    st.success(f"✅ REFUND CASH TO RENTER NOW: Php{refund_amount:,.2f}")

                                st.write("#### 🖊️ Final Sign-off")
                                
                                # --- Renter Return Signature ---
                                st.markdown(f"<u><b>{b['renter_name']}</b></u><br><small>Renter</small>", unsafe_allow_html=True)
                                if f"clr_sret_{b['id']}" not in st.session_state: 
                                    st.session_state[f"clr_sret_{b['id']}"] = 0
                                s_ret = st_canvas(
                                    stroke_width=3, 
                                    stroke_color="#000000", 
                                    background_color="#FFFFFF", 
                                    height=140, 
                                    width=350, 
                                    key=f"sret_canvas_{b['id']}_{st.session_state[f'clr_sret_{b['id']}']}"
                                )
                                if st.button("Clear Renter Pad", use_container_width=True, key=f"btn_clr_sret_{b['id']}"): 
                                    st.session_state[f"clr_sret_{b['id']}"] += 1
                                    st.rerun()

                                st.divider()

                                # --- Affiliate Return Signature ---
                                st.markdown(f"<u><b>{affiliate_full_name}</b></u><br><small>Affiliate/Host</small>", unsafe_allow_html=True)
                                if f"clr_sreta_{b['id']}" not in st.session_state: 
                                    st.session_state[f"clr_sreta_{b['id']}"] = 0
                                s_reta = st_canvas(
                                    stroke_width=3, 
                                    stroke_color="#000000", 
                                    background_color="#FFFFFF", 
                                    height=140, 
                                    width=350, 
                                    key=f"sreta_canvas_{b['id']}_{st.session_state[f'clr_sreta_{b['id']}']}"
                                )
                                if st.button("Clear Host Pad", use_container_width=True, key=f"btn_clr_sreta_{b['id']}"): 
                                    st.session_state[f"clr_sreta_{b['id']}"] += 1
                                    st.rerun()

                                st.write("")
                                submit = st.button("✅ COMPLETE JOURNEY & CLOSE OUT", type="primary", use_container_width=True, key=f"btn_close_{b['id']}")

                                if submit:
                                    has_sig = s_ret.image_data is not None and len(s_ret.json_data.get("objects", [])) > 0
                                    has_sig_a = s_reta.image_data is not None and len(s_reta.json_data.get("objects", [])) > 0
                                    
                                    if not has_sig or not has_sig_a:
                                        st.error("Both Renter and Affiliate signatures are required to close the trip.")
                                    elif settlement_type == "Self-Drive" and not d_ok and not img_damage:
                                        st.error("Upload damage photos to proceed.")
                                    else:
                                        d_img_path = ",".join([save_file(img) for img in img_damage]) if img_damage else None
                                        
                                        with st.spinner("Generating Settlement PDF and closing trip..."):
                                            try:
                                                pdf_bytes = generate_return_receipt(
                                                    b['booking_ref'], b['renter_name'], f"{b['make']} {b['model']}", b['plate'], 
                                                    float(fuel_cost), float(cleaning_fee), float(damage_fee), float(late_fee), float(driver_extras), float(rfid_fee), 
                                                    float(total_deduct), float(refund_amount), s_ret.image_data, s_reta.image_data
                                                )
                                                
                                                pdf_filepath = os.path.join(UPLOAD_DIR, f"Settlement_{b['booking_ref']}.pdf")
                                                with open(pdf_filepath, "wb") as f: f.write(pdf_bytes)
                                                
                                                aff_data = pd.read_sql_query("SELECT email FROM platform_users WHERE username=?", conn, params=(st.session_state.username,))
                                                aff_email = aff_data.iloc[0]['email'] if not aff_data.empty else None
                                                
                                                if b['renter_email']:
                                                    r_subject = f"DriveElite: Return Settlement Receipt (#{b['booking_ref']})"
                                                    r_body = f"Thank you for using DriveElite!\n\nAttached is your official settlement receipt and deposit breakdown.\n\nTotal Deductions: Php{total_deduct:,.2f}\nRefund Amount: Php{refund_amount:,.2f}"
                                                    r_sent, r_err = send_pdf_email(b['renter_email'], r_subject, r_body, pdf_bytes, f"Settlement_{b['booking_ref']}.pdf")
                                                    if not r_sent: 
                                                        st.warning(f"⚠️ Renter Email Delayed: {r_err}")
                                                
                                                if aff_email:
                                                    a_subject = f"✅ DriveElite: Trip Settled & Closed (#{b['booking_ref']})"
                                                    a_body = "The trip is successfully closed!\n\nAttached is your copy of the official settlement receipt and deductions breakdown."
                                                    a_sent, a_err = send_pdf_email(aff_email, a_subject, a_body, pdf_bytes, f"Settlement_{b['booking_ref']}.pdf")
                                                    if not a_sent: 
                                                        st.warning(f"⚠️ Affiliate Email Delayed: {a_err}")
                                                
                                                conn.execute("""
                                                    UPDATE bookings 
                                                    SET status = 'COMPLETED', payout_status = 'PENDING',
                                                        damage_img = ?, rfid_fee = ?, damage_fee = ?, late_fee = ?, fuel_fee = ?, cleaning_fee = ?, dispute_status = 'CLEAN' 
                                                    WHERE id = ?
                                                """, (d_img_path, float(rfid_fee + driver_extras), float(damage_fee), float(late_fee), float(fuel_cost), float(cleaning_fee), b['id']))
                                                
                                                conn.execute("UPDATE vehicles SET booking_status = 'AVAILABLE' WHERE id = ?", (b['vehicle_id'],))
                                                conn.commit()
                                                
                                                st.success("✅ Trip closed & Settlement Receipt emailed to both parties!")
                                                time.sleep(3)
                                                st.rerun()
                                                
                                            except Exception as e:
                                                st.error(f"Error: {e}")

        except Exception as e:
            st.error(f"System Error loading bookings: {e}")

    # --- TAB 1: MY ASSETS ---
    with tabs[1]:
        st.markdown("<h3 style='text-align: center;'>MY FLEET CONTROLS</h3>", unsafe_allow_html=True)
        fleet = load_affiliate_fleet_cached(st.session_state.username)
        if fleet.empty: st.info("You haven't added any vehicles yet.")
        for _, c in fleet.iterrows():
            v_ref = c.get('ref_no') if pd.notnull(c.get('ref_no')) else 'PENDING'
            with st.expander(f" #{v_ref} | {c['make']} {c['model']} ({c['plate']}) - Status: {c['booking_status']} (Admin: {c['admin_status']})"):
                if c['admin_status'] == 'APPROVED':
                    if c['booking_status'] == 'AVAILABLE' and st.button("Hide Vehicle", key=f"h_{c['id']}"):
                        conn.execute("UPDATE vehicles SET booking_status = 'UNAVAILABLE' WHERE id = ?", (c['id'],))
                        conn.commit(); st.rerun()
                    elif c['booking_status'] == 'UNAVAILABLE' and st.button("Repost Vehicle", key=f"s_{c['id']}"):
                        conn.execute("UPDATE vehicles SET booking_status = 'AVAILABLE' WHERE id = ?", (c['id'],))
                        conn.commit(); st.rerun()

    # --- TAB 2: ADD ASSET ---
    with tabs[2]:
        st.markdown("<h3 style='text-align: center;'>REGISTER A VEHICLE</h3>", unsafe_allow_html=True)
        st.caption("Specify the vehicle's garage location so renters can see the approximate pickup area.")
        
        with st.form("add_v"):
            st.write("#### 🚗 Vehicle Information")
            c1, c2, c3, c4 = st.columns(4)
            cat = c1.selectbox("CAR TYPE", list(FIXED_RATES.keys()))
            ma = c2.text_input("MAKE (e.g., Nissan)")
            mo = c3.text_input("MODEL (e.g., Terra VE)")
            ye = c4.text_input("YEAR (e.g., 2022)")
            
            st.write("#### 📍 Garage / Base Location")
            loc_col1, loc_col2, loc_col3 = st.columns(3)
            garage_brgy = loc_col1.text_input("Barangay", placeholder="e.g., Kapitolyo")
            garage_city = loc_col2.text_input("City / Municipality", placeholder="e.g., Pasig City")
            garage_prov = loc_col3.text_input("Province / Metro Area", placeholder="e.g., Metro Manila or Cebu") 

            st.write("#### ⚙️ Operational Specs")
            c5, c6, c7, c8 = st.columns(4)
            pl = c5.text_input("PLATE NUMBER")
            pf = c6.selectbox("PREF. FUEL", ["Premium Unleaded", "Turbo Diesel", "Diesel"])
            tp = c7.text_input("TIRE PRESSURE", placeholder="e.g., 32 PSI")
            
            with c8:
                st.write("SERVICE TYPE")
                service_type = st.radio(" ", ["Self-Drive", "With Driver"], horizontal=True, label_visibility="collapsed")
                is_with_driver = 1 if service_type == "With Driver" else 0
            
            st.write("#### 📄 Document Uploads")
            c9, c10, c11 = st.columns(3)
            vi = c9.file_uploader("Vehicle Photo", type=['jpg','png'])
            or_cr_files = c10.file_uploader("Upload OR & CR (2 files)", type=['jpg','png','pdf'], accept_multiple_files=True)
            ins = c11.file_uploader("Insurance Policy", type=['pdf','jpg','png'])
            
            st.divider()
            
            if st.form_submit_button("SUBMIT FOR APPROVAL", type="primary", use_container_width=True):
                if ma and mo and ye and pl and garage_brgy and garage_city and garage_prov and vi and len(or_cr_files) >= 1 and ins:
                    try:
                        current_year = datetime.date.today().year
                        calculated_age = max(0, current_year - int(ye.strip()))
                    except ValueError:
                        calculated_age = 0
                    
                    new_ref_no = str(random.randint(100000, 999999))
                    
                    car_img_path = save_file(vi)
                    or_path = save_file(or_cr_files[0]) if len(or_cr_files) > 0 else ""
                    cr_path = save_file(or_cr_files[1]) if len(or_cr_files) > 1 else or_path
                    ins_path = save_file(ins)
                    
                    combined_location = f"Brgy. {garage_brgy.strip().title()}, {garage_city.strip().title()}"
                    
                    # 1. Insert vehicle into database
                    conn.execute("""
                        INSERT INTO vehicles (
                            owner_username, make, model, year, vehicle_age, plate, bank_name, account_no, 
                            vehicle_img, or_img, cr_img, insurance_img, category, 
                            approved_price, ref_no, admin_status, booking_status, is_with_driver,
                            tire_pressure, preferred_fuel, location
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING', 'UNAVAILABLE', ?, ?, ?, ?)
                    """, (st.session_state.username, ma.title(), mo.title(), ye, calculated_age, pl.upper(), "Profile", "Profile", 
                          car_img_path, or_path, cr_path, ins_path, cat, 
                          FIXED_RATES.get(cat, 0), new_ref_no, is_with_driver, tp, pf, combined_location))
                    
                    # 2. TRIGGER AUTO-DISCOVERY HOOK FOR ADMIN EXPANSION RADAR
                    auto_register_city_hook(conn, garage_prov, garage_city)
                    
                    conn.commit()
                    conn.commit()

                    # --- EMAIL NOTIFICATION: NEW VEHICLE PENDING APPROVAL ---
                    try:
                        admin_email = os.environ.get("ADMIN_EMAIL", "contact@driveelite.ph")
                        send_alert_email(
                            to_email=admin_email,
                            subject=f"🚗 DriveElite Admin: New Vehicle Pending Approval (#{new_ref_no})",
                            body=(
                                f"Hello Admin,\n\n"
                                f"Affiliate @{st.session_state.username} has submitted a new vehicle for approval:\n\n"
                                f"Ref: #{new_ref_no}\n"
                                f"Vehicle: {ye} {ma.title()} {mo.title()} ({pl.upper()})\n"
                                f"Location: {combined_location}, {garage_prov.strip().title()}\n\n"
                                f"Please log in to the Admin Command Center -> Assets to review documents and set the approved rate."
                            )
                        )
                    except Exception as e:
                        print(f"New vehicle email error: {e}")

                    st.success(f"SUCCESS: Vehicle Submitted! Ref #{new_ref_no} & City registered to expansion radar.")
                  
                else: 
                    st.error("Please fill all required fields (including Garage Barangay, City, and Province) and upload all documents.")

    # --- TAB 3: ADD DRIVER ---
    with tabs[3]:
        st.markdown("<h3 style='text-align: center;'>REGISTER A DRIVER</h3>", unsafe_allow_html=True)
        with st.form("add_d"):
            c1, c2, c3 = st.columns(3)
            df_first = c1.text_input("First Name").title()
            df_mid = c2.text_input("Middle Name").title()
            df_last = c3.text_input("Last Name").title()
            c_contact, c_age = st.columns(2)
            d_contact = c_contact.text_input("Contact No.")
            d_age = c_age.number_input("Age", min_value=18, max_value=99, step=1)
            d_address = st.text_area("Full Address")
            is_owner = st.checkbox("I am the driver (Owner driving)")
            d_gov = st.file_uploader("Upload Govt ID", type=['jpg','png'])
            d_lic = st.file_uploader("Upload Professional License", type=['jpg','png'])
            
            if st.form_submit_button("SUBMIT DRIVER FOR APPROVAL", type="primary"):
                if df_first and df_last and d_contact and d_gov and d_lic:
                    conn.execute("INSERT INTO drivers (owner_username, first_name, middle_name, last_name, age, address, contact_number, is_owner, govt_id_img, license_img, admin_status) VALUES (?,?,?,?,?,?,?,?,?,?, 'PENDING')", 
                                 (st.session_state.username, df_first, df_mid, df_last, d_age, d_address, d_contact, 1 if is_owner else 0, save_file(d_lic), save_file(d_gov)))
                    conn.commit()
                    
                    admin_phone = "09688811400"
                    admin_email = "contact@driveelite.ph"
                    subject = " Action Required: New Driver Pending Approval"
                    body = f"Hello Admin,\n\nAffiliate @{st.session_state.username} has just registered a new driver: {df_first} {df_last}.\n\nPlease review documents."
                    
                    send_sms_alert(admin_phone, f"DriveElite Admin: Affiliate @{st.session_state.username} registered a new driver.")
                    send_alert_email(admin_email, subject, body)

                    st.success("SUCCESS: Driver Submitted!")
                else: 
                    st.error("Please fill required fields.")
        
        my_drivers = pd.read_sql_query("SELECT first_name, last_name, contact_number, admin_status FROM drivers WHERE owner_username = ?", conn, params=(st.session_state.username,))
        if not my_drivers.empty: 
            st.dataframe(my_drivers, hide_index=True, use_container_width=True)

    # --- TAB 4: PROFILE & BANK SETTINGS ---
    with tabs[4]:
        st.markdown("<h3 style='text-align: center;'>💼 PROFILE & BANK SETTINGS</h3>", unsafe_allow_html=True)
        st.caption("Update your personal profile and payout bank account details at any time without re-registering.")
        
        user_record = pd.read_sql_query("SELECT full_name, email, contact_number, bank_name, account_no, bank_acc_name FROM platform_users WHERE username=?", conn, params=(st.session_state.username,))
        
        if not user_record.empty:
            u_row = user_record.iloc[0]
            with st.form("affiliate_profile_form"):
                st.write("#### 👤 Personal Information")
                p_name = st.text_input("Full Name", value=str(u_row.get('full_name', '') if pd.notnull(u_row.get('full_name')) else ''))
                p_email = st.text_input("Email Address", value=str(u_row.get('email', '') if pd.notnull(u_row.get('email')) else ''))
                p_contact = st.text_input("Contact Number", value=str(u_row.get('contact_number', '') if pd.notnull(u_row.get('contact_number')) else ''))
                
                st.write("#### 🏦 Payout Bank Account Information")
                p_bank = st.text_input("Bank Name (e.g., BPI, UnionBank, GCash)", value=str(u_row.get('bank_name', '') if pd.notnull(u_row.get('bank_name')) else ''))
                p_acc_no = st.text_input("Bank Account Number", value=str(u_row.get('account_no', '') if pd.notnull(u_row.get('account_no')) else ''))
                p_acc_name = st.text_input("Bank Account Name", value=str(u_row.get('bank_acc_name', '') if pd.notnull(u_row.get('bank_acc_name')) else ''))
                
                st.divider()
                if st.form_submit_button("💾 SAVE PROFILE & BANK UPDATES", type="primary", use_container_width=True):
                    try:
                        conn.execute("""
                            UPDATE platform_users 
                            SET full_name = ?, email = ?, contact_number = ?, bank_name = ?, account_no = ?, bank_acc_name = ?
                            WHERE username = ?
                        """, (p_name, p_email, p_contact, p_bank, p_acc_no, p_acc_name, st.session_state.username))
                        conn.commit()
                        st.success("✅ Profile and payout bank settings successfully updated!")
                        time.sleep(1)
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ Failed to update profile: {e}")

    # --- TAB 5: REVIEWS ---
    with tabs[5]:
        st.markdown("<h3 style='text-align: center;'>⭐ Guest Reviews</h3>", unsafe_allow_html=True)
        query_reviews = """
            SELECT b.rating, b.review, b.pickup_time, u.full_name as renter_name, v.make, v.model, v.plate
            FROM bookings b JOIN vehicles v ON b.vehicle_id = v.id JOIN platform_users u ON b.renter_username = u.username
            WHERE v.owner_username = ? AND b.rating IS NOT NULL ORDER BY b.id DESC
        """
        try:
            reviews_df = pd.read_sql_query(query_reviews, conn, params=(st.session_state.username,))
            if reviews_df.empty: 
                st.info("No reviews yet!")
            else:
                for _, rev in reviews_df.iterrows():
                    with st.container(border=True):
                        if pd.notna(rev['rating']) and rev['rating'] != "":
                            stars = '⭐' * int(float(rev['rating']))
                        else:
                            stars = "No rating provided"
                            
                        st.markdown(f"#### {stars} - {rev['make']} {rev['model']} ({rev['plate']})")
                        st.caption(f"🕵️‍♂️ Renter: {rev['renter_name']} | 📅 Date: {str(rev['pickup_time'])[:10]}")
                        if pd.notna(rev['review']) and str(rev['review']).strip(): 
                            st.info(f"💬 \"{rev['review']}\"")
        except Exception as e: 
            pass

if __name__ == "__main__":
    main()
