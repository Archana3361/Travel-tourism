# admin.py - Side Panel Version with Destination Management
from sys import path
import tkinter as tk
from tkinter import ttk, messagebox
from models import db, User, Booking, Destination 
from server import app
import webbrowser
import os
from PIL import Image, ImageTk 
import pandas as pd
from decimal import Decimal

# --- FIX IMPORTS: Added threading and subprocess for robust chart generation ---
import threading
import subprocess 

# --- Global Configuration ---
ANALYTICS_DIR = 'public/analytics'
os.makedirs(ANALYTICS_DIR, exist_ok=True)
STATUS_OPTIONS = ["Confirmed", "Pending", "Cancelled"] 


def open_admin():
    with app.app_context():
        # Make root accessible to nested functions
        global root 
        root = tk.Tk()
        root.title("Travel & Tourism - ADMIN PANEL")
        root.geometry("1400x800") 
        root.configure(bg="#f8f9fa")

        # --- Frames Setup ---
        main_container = tk.Frame(root, bg="#f8f9fa")
        main_container.pack(fill='both', expand=True, padx=0, pady=0)

        side_panel = tk.Frame(main_container, width=250, bg="#2c3e50")
        side_panel.pack(side="left", fill="y")
        side_panel.pack_propagate(False) 

        global content_frame
        content_frame = tk.Frame(main_container, bg="#f8f9fa")
        content_frame.pack(side="right", fill="both", expand=True, padx=20, pady=20)
        
        # --- Common Variables and Helpers ---
        global tree_bookings, tree_users, tree_destinations, status_var
        tree_bookings = None
        tree_users = None
        tree_destinations = None
        status_var = tk.StringVar(root)
        
        global dest_id_var, dest_name_var, dest_country_var, dest_price_var, dest_popular_var
        dest_id_var = tk.StringVar(root)
        dest_name_var = tk.StringVar(root)
        dest_country_var = tk.StringVar(root)
        dest_price_var = tk.DoubleVar(root)
        dest_popular_var = tk.BooleanVar(root)


        # --- Core UI Management Functions ---

        def clear_content():
            for widget in content_frame.winfo_children():
                widget.destroy()
        
        def show_frame(target_function):
            clear_content()
            target_function()
            
        # --- CRUD & Data Loading Functions (Omitted for brevity, but exist in file) ---
        
        def get_selected_booking_id():
            selected_item = tree_bookings.selection()
            if not selected_item:
                messagebox.showwarning("Selection Error", "Please select a booking from the list first.")
                return None
            return tree_bookings.item(selected_item)['values'][0] 

        def load_bookings():
            """Fetches and displays all booking records in the tree_bookings widget."""
            global tree_bookings
            if not tree_bookings: return
            for i in tree_bookings.get_children(): tree_bookings.delete(i)
            
            bookings = Booking.query.join(User).order_by(Booking.booked_at.desc()).all()
            for b in bookings:
                dates = f"{b.checkin.strftime('%Y-%m-%d')} → {b.checkout.strftime('%Y-%m-%d')}"
                booked = b.booked_at.strftime("%Y-%m-%d %H:%M")
                dest_name = b.destination_obj.name if b.destination_obj else 'N/A'
                
                tree_bookings.insert('', 'end', values=(
                    b.id, 
                    b.user.name, 
                    dest_name, 
                    dates, 
                    b.guests, 
                    f"${b.total:.2f}", 
                    booked,
                    b.status.capitalize() 
                ))
        
        # === NEW FUNCTION FOR QUICK CONFIRM ===
        def confirm_selected_booking():
            """Quickly updates the selected booking status to 'Confirmed'."""
            booking_id = get_selected_booking_id()
            if not booking_id: return
            
            try:
                booking = Booking.query.get(booking_id)
                if booking:
                    if booking.status.lower() == 'confirmed':
                        messagebox.showwarning("Warning", f"Booking ID {booking_id} is already Confirmed.")
                        return
                        
                    booking.status = 'confirmed' # Set to 'confirmed'
                    db.session.commit()
                    messagebox.showinfo("Success", f"Booking ID {booking_id} **QUICKLY CONFIRMED!** ✅")
                    load_bookings() # Refresh the table
                else:
                    messagebox.showerror("Error", "Booking not found.")
            except Exception as e:
                db.session.rollback()
                messagebox.showerror("Database Error", f"Failed to confirm status: {e}")

        # === EXISTING FUNCTION FOR CUSTOM STATUS CHANGE ===
        def update_booking_status():
            """Updates the selected booking status based on the dropdown value."""
            booking_id = get_selected_booking_id()
            if not booking_id: return
            new_status = status_var.get()
            
            try:
                booking = Booking.query.get(booking_id)
                if booking:
                    booking.status = new_status.lower() 
                    db.session.commit()
                    messagebox.showinfo("Success", f"Booking ID {booking_id} status updated to {new_status}!")
                    load_bookings() 
                else:
                    messagebox.showerror("Error", "Booking not found.")
            except Exception as e:
                db.session.rollback()
                messagebox.showerror("Database Error", f"Failed to update status: {e}")

        def load_users():
            global tree_users
            if not tree_users: return
            for i in tree_users.get_children(): tree_users.delete(i)
            users = User.query.all()
            for u in users:
                created = u.created_at.strftime("%Y-%m-%d")
                tree_users.insert('', 'end', values=(u.id, u.name, u.email, u.role, created))

        def load_destinations():
            global tree_destinations
            if not tree_destinations: return
            for i in tree_destinations.get_children(): tree_destinations.delete(i)
            
            try:
                destinations = Destination.query.all()
                for d in destinations:
                    price = f"${d.price_per_person:,.2f}" if d.price_per_person else "$0.00"
                    popular = "✅ Yes" if d.is_popular else "❌ No"
                    tree_destinations.insert('', 'end', values=(
                        d.id, d.name, d.country, price, popular
                    ))
            except Exception as e:
                print(f"Error loading destinations: {e}")
                messagebox.showerror("Database Error", "Failed to load destinations.")

        def clear_destination_form():
            dest_id_var.set("")
            dest_name_var.set("")
            dest_country_var.set("")
            dest_price_var.set(0.00)
            dest_popular_var.set(False)

        def add_update_destination():
            name = dest_name_var.get().strip()
            country = dest_country_var.get().strip()
            
            try:
                price = dest_price_var.get()
                if price <= 0: raise ValueError("Price must be greater than zero.")
            except:
                messagebox.showerror("Input Error", "Price must be a valid positive number.")
                return

            if not name or not country:
                messagebox.showerror("Input Error", "Name and Country are required.")
                return
            
            dest_id = dest_id_var.get()
            
            try:
                if dest_id:
                    destination = Destination.query.get(dest_id)
                    if destination:
                        destination.name = name
                        destination.country = country
                        destination.price_per_person = Decimal(str(price))
                        destination.is_popular = dest_popular_var.get()
                        db.session.commit()
                        messagebox.showinfo("Success", f"Destination '{name}' updated successfully!")
                else:
                    new_dest = Destination(
                        name=name,
                        country=country,
                        price_per_person=Decimal(str(price)),
                        is_popular=dest_popular_var.get(),
                        image_url="default.jpg"
                    )
                    db.session.add(new_dest)
                    db.session.commit()
                    messagebox.showinfo("Success", f"Destination '{name}' added successfully!")
                
                load_destinations()
                clear_destination_form()
            except Exception as e:
                db.session.rollback()
                messagebox.showerror("Database Error", f"Failed to save destination: {e}")

        def delete_destination():
            selected_item = tree_destinations.selection()
            if not selected_item:
                messagebox.showwarning("Selection Error", "Please select a destination to delete.")
                return
            
            dest_id = tree_destinations.item(selected_item)['values'][0]
            dest_name = tree_destinations.item(selected_item)['values'][1]

            if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete '{dest_name}' (ID: {dest_id})?"):
                try:
                    destination = Destination.query.get(dest_id)
                    if destination:
                        if Booking.query.filter_by(destination_id=dest_id).first():
                             messagebox.showerror("Error", "Cannot delete destination with existing bookings!")
                             return
                        
                        db.session.delete(destination)
                        db.session.commit()
                        messagebox.showinfo("Success", f"Destination '{dest_name}' deleted.")
                        load_destinations()
                        clear_destination_form()
                    else:
                        messagebox.showerror("Error", "Destination not found.")
                except Exception as e:
                    db.session.rollback()
                    messagebox.showerror("Database Error", f"Failed to delete destination: {e}")

        def select_destination(event):
            try:
                selected_item = tree_destinations.selection()[0]
                values = tree_destinations.item(selected_item)['values']
                price_str = str(values[3]).replace('$', '').replace(',', '')
                price = float(price_str)
                
                dest_id_var.set(values[0])
                dest_name_var.set(values[1])
                dest_country_var.set(values[2])
                dest_price_var.set(price)
                dest_popular_var.set(values[4].startswith("✅"))

            except IndexError:
                pass 
        
        
        # === FIX: NEW THREADED FUNCTION TO RUN ANALYTICS.PY ===
        def run_analytics_script_threaded(chart_label):
            # 1. Update GUI to show progress
            chart_label.config(text="Generating charts... This may take a few seconds.", 
                               font=("Arial", 16), fg="#1e3c72")
            root.update() # Force GUI to show the message immediately

            # 2. Define the worker function for the thread
            def worker():
                try:
                    # Use subprocess.run to execute and WAIT for analytics.py to finish
                    # The 'check=True' will raise an error if the script fails (non-zero exit code)
                    result = subprocess.run(['python', 'analytics.py'], check=True, capture_output=True, text=True)
                    print("Analytics Script Output:\n", result.stdout)
                    
                    # 3. Call load_chart back on the main Tkinter thread (using root.after(0, ...))
                    # We add a small 500ms delay to ensure the file lock is fully released before PIL reads the file.
                    root.after(500, lambda: load_chart(chart_label))

                except subprocess.CalledProcessError as e:
                    print("Analytics Script Error:\n", e.stderr)
                    # Report error back on the main Tkinter thread
                    root.after(0, lambda: chart_label.config(text=f"Analytics Script Failed!\nCheck console for Python errors.\nError Code: {e.returncode}", 
                                                                    font=("Arial", 16), fg="red"))
                except Exception as e:
                    root.after(0, lambda: chart_label.config(text=f"System Error running analytics: {e}", 
                                                                    font=("Arial", 16), fg="red"))

            # 4. Start the worker thread
            thread = threading.Thread(target=worker)
            thread.start()
        
        # === EXISTING FUNCTION: load_chart (Slightly refined error message) ===
        def load_chart(chart_label):
            chart_path = os.path.join(ANALYTICS_DIR, "destination_bar.png") 
            
            if os.path.exists(chart_path):
                try:
                    # Use the correct image path
                    img = Image.open(chart_path)
                    img = img.resize((700, 450), Image.Resampling.LANCZOS)
                    photo = ImageTk.PhotoImage(img)
                    
                    chart_label.config(image=photo, text="")
                    chart_label.image = photo 
                except Exception as e:
                    # Improved error message for debugging file access issues
                    chart_label.config(text=f"Error loading chart: {e}\n(File may be in use or corrupted)", font=("Arial", 16), fg="red")
                    chart_label.image = None
            else:
                chart_label.config(text="No Chart Yet\nRun: 'Generate Charts' button", font=("Arial", 16), fg="gray")
                chart_label.image = None
        
        def open_report():
            report_path = os.path.join(ANALYTICS_DIR, 'report.pdf')
            if os.path.exists(report_path):
                webbrowser.open_new(os.path.abspath(report_path)) 
            else:
                messagebox.showwarning("Missing", "Report not generated yet!\nRun the 'Generate Charts' button.")


        # --- Panel Builders ---

        def build_bookings_panel():
            global tree_bookings, status_var
            
            tk.Label(content_frame, text="All Booking Management", font=("Helvetica", 20, "bold"), bg="#f8f9fa", fg="#2c3e50").pack(pady=10)

            # Treeview (Bookings)
            booking_columns = ('ID', 'User', 'Dest', 'Dates', 'Guests', 'Total', 'Booked', 'Status')
            tree_bookings = ttk.Treeview(content_frame, columns=booking_columns, show='headings', height=18)
            col_widths = {'ID': 50, 'User': 120, 'Dest': 180, 'Dates': 180, 'Guests': 80, 'Total': 80, 'Booked': 150, 'Status': 100}
            for col, width in col_widths.items():
                tree_bookings.column(col, width=width, anchor='center' if col not in ['User', 'Dest'] else 'w')
                tree_bookings.heading(col, text=col)

            tree_bookings.pack(fill='both', expand=True, padx=10, pady=10)
            
            # Status Update Controls Frame
            status_frame = tk.Frame(content_frame, bg="#f8f9fa", pady=10)
            status_frame.pack(fill='x', padx=10)
            
            # === NEW QUICK CONFIRM BUTTON ===
            btn_quick_confirm = tk.Button(status_frame, text="✅ QUICK CONFIRM PENDING", 
                                          command=confirm_selected_booking, 
                                          bg="#2ecc71", fg="white", font=("Arial", 10, "bold"), relief=tk.FLAT)
            btn_quick_confirm.pack(side=tk.LEFT, padx=10)
            
            tk.Label(status_frame, text="Change to Custom Status:", bg="#f8f9fa", font=("Arial", 10)).pack(side=tk.LEFT, padx=(30, 10))

            # Status Dropdown
            status_var.set(STATUS_OPTIONS[0])
            status_menu = ttk.Combobox(status_frame, textvariable=status_var, values=STATUS_OPTIONS, state="readonly", width=12)
            status_menu.pack(side=tk.LEFT, padx=5)

            # Update Status Button (uses dropdown value)
            btn_update_status = tk.Button(status_frame, text="Set Status", command=update_booking_status, bg="#3498db", fg="white", font=("Arial", 10, "bold"), relief=tk.FLAT)
            btn_update_status.pack(side=tk.LEFT, padx=10)

            # Refresh button
            btn_refresh_bookings = tk.Button(status_frame, text="Refresh Bookings", command=load_bookings, bg="#f39c12", fg="white", font=("Arial", 10, "bold"), relief=tk.FLAT)
            btn_refresh_bookings.pack(side=tk.LEFT, padx=20)
            
            load_bookings()
        
        def build_destinations_panel():
            global tree_destinations
            
            tk.Label(content_frame, text="Destination Management (CRUD)", font=("Helvetica", 20, "bold"), bg="#f8f9fa", fg="#2c3e50").pack(pady=10)

            form_frame = tk.LabelFrame(content_frame, text="Add/Edit Destination", bg="#f8f9fa", padx=15, pady=10)
            form_frame.pack(fill='x', padx=10, pady=10)
            
            input_grid = tk.Frame(form_frame, bg="#f8f9fa")
            input_grid.pack(pady=5)

            ttk.Label(input_grid, text="ID:").grid(row=0, column=0, padx=5, pady=5, sticky='e')
            ttk.Entry(input_grid, textvariable=dest_id_var, state='readonly', width=5).grid(row=0, column=1, padx=5, pady=5, sticky='w')
            
            ttk.Label(input_grid, text="Name:").grid(row=0, column=2, padx=5, pady=5, sticky='e')
            ttk.Entry(input_grid, textvariable=dest_name_var, width=25).grid(row=0, column=3, padx=5, pady=5, sticky='w')
            
            ttk.Label(input_grid, text="Country:").grid(row=0, column=4, padx=5, pady=5, sticky='e')
            ttk.Entry(input_grid, textvariable=dest_country_var, width=20).grid(row=0, column=5, padx=5, pady=5, sticky='w')

            ttk.Label(input_grid, text="Price/Person ($):").grid(row=1, column=0, padx=5, pady=5, sticky='e')
            ttk.Entry(input_grid, textvariable=dest_price_var, width=10).grid(row=1, column=1, padx=5, pady=5, sticky='w')

            ttk.Checkbutton(input_grid, text="Is Popular?", variable=dest_popular_var).grid(row=1, column=2, columnspan=2, padx=5, pady=5, sticky='w')

            btn_frame = tk.Frame(form_frame, bg="#f8f9fa")
            btn_frame.pack(pady=10)

            tk.Button(btn_frame, text="Save/Update Destination", command=add_update_destination, bg="#27ae60", fg="white", font=("Arial", 10, "bold"), relief=tk.FLAT).pack(side=tk.LEFT, padx=10)
            tk.Button(btn_frame, text="Clear Form", command=clear_destination_form, bg="#f1c40f", fg="white", font=("Arial", 10, "bold"), relief=tk.FLAT).pack(side=tk.LEFT, padx=10)
            tk.Button(btn_frame, text="Delete Selected", command=delete_destination, bg="#e74c3c", fg="white", font=("Arial", 10, "bold"), relief=tk.FLAT).pack(side=tk.LEFT, padx=10)
            
            list_frame = tk.LabelFrame(content_frame, text="All Destinations", bg="#f8f9fa", padx=10, pady=10)
            list_frame.pack(fill='both', expand=True, padx=10, pady=10)
            
            dest_cols = ('ID', 'Name', 'Country', 'Price', 'Popular')
            tree_destinations = ttk.Treeview(list_frame, columns=dest_cols, show='headings', height=15)
            col_widths = {'ID': 50, 'Name': 200, 'Country': 150, 'Price': 100, 'Popular': 100}
            for col, width in col_widths.items():
                tree_destinations.column(col, width=width, anchor='center' if col in ['ID', 'Price', 'Popular'] else 'w')
                tree_destinations.heading(col, text=col)

            tree_destinations.pack(fill='both', expand=True)
            tree_destinations.bind('<<TreeviewSelect>>', select_destination)
            
            load_destinations()
            clear_destination_form()

        def build_users_panel():
            global tree_users
            
            tk.Label(content_frame, text="All Registered Users", font=("Helvetica", 20, "bold"), bg="#f8f9fa", fg="#2c3e50").pack(pady=10)

            tree_users = ttk.Treeview(content_frame, columns=('ID', 'Name', 'Email', 'Role', 'Created'), show='headings', height=18)
            tree_users.column('ID', width=50, anchor='center')
            tree_users.column('Name', width=150, anchor='w')
            tree_users.column('Email', width=250, anchor='w')
            tree_users.column('Role', width=100, anchor='center')
            tree_users.column('Created', width=150, anchor='center')
            for col in tree_users['columns']: tree_users.heading(col, text=col)
            tree_users.pack(fill='both', expand=True, padx=10, pady=10)
            
            btn_refresh_users = tk.Button(content_frame, text="Refresh Users", command=load_users, bg="#27ae60", fg="white", font=("Arial", 10, "bold"), relief=tk.FLAT)
            btn_refresh_users.pack(pady=10)
            
            load_users()

        def build_analytics_panel():
            tk.Label(content_frame, text="Bookings & Revenue Analytics", font=("Helvetica", 20, "bold"), bg="#f8f9fa", fg="#2c3e50").pack(pady=10)

            chart_display_frame = tk.Frame(content_frame, bg="#ecf0f1", relief=tk.SUNKEN, bd=1)
            chart_display_frame.pack(pady=10, padx=10, fill='x')
            
            chart_label = tk.Label(chart_display_frame, text="Loading Chart...", font=("Arial", 16), bg="#ecf0f1", fg="gray")
            chart_label.pack(expand=True, fill='both', padx=5, pady=5)
            
            load_chart(chart_label)

            analytics_controls = tk.Frame(content_frame, bg="#f8f9fa")
            analytics_controls.pack(pady=20)

            # === FIX: Call the new threaded function instead of os.system ===
            btn_generate = tk.Button(analytics_controls, text="Generate Charts & Report (Run analytics.py)", 
                                     command=lambda: run_analytics_script_threaded(chart_label), 
                                     bg="#1e3c72", fg="white", font=("Arial", 10, "bold"), relief=tk.FLAT)
            btn_generate.pack(side=tk.LEFT, padx=10)
            
            btn_open_report = tk.Button(analytics_controls, text="Open Full Report (PDF)", 
                                        command=open_report, 
                                        bg="#e74c3c", fg="white", font=("Arial", 10, "bold"), relief=tk.FLAT)
            btn_open_report.pack(side=tk.LEFT, padx=10)

        # --- Side Panel Navigation Buttons ---
        
        tk.Label(side_panel, text="ADMIN", font=("Helvetica", 18, "bold"), bg="#2c3e50", fg="#3498db").pack(pady=(30, 10))
        tk.Label(side_panel, text="Control Panel", font=("Helvetica", 10), bg="#2c3e50", fg="white").pack(pady=(0, 20))


        def create_nav_button(text, command):
            btn = tk.Button(side_panel, text=text, command=lambda: show_frame(command),
                            font=("Arial", 12, "bold"), bg="#34495e", fg="white", 
                            activebackground="#546c7c", activeforeground="white",
                            bd=0, padx=10, pady=10, width=20, anchor='w')
            btn.pack(pady=5, padx=10, fill='x')

        # Create the buttons
        create_nav_button("🗺️ Destinations", build_destinations_panel)
        create_nav_button("📅 All Bookings", build_bookings_panel)
        create_nav_button("👥 All Users", build_users_panel)
        create_nav_button("📊 Analytics", build_analytics_panel)
        
        # --- Initialization ---
        
        # Start with the Bookings panel open
        show_frame(build_bookings_panel)

        root.mainloop()

if __name__ == '__main__':
    # Ensure this is defined outside the function scope as well
    ANALYTICS_DIR = 'public/analytics' 
    os.makedirs(ANALYTICS_DIR, exist_ok=True)
    open_admin()