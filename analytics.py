# analytics.py - FULLY FIXED & COMPLETE (5 Charts + PDF Report)
import matplotlib.pyplot as plt
import os
from collections import Counter
from datetime import datetime
from models import db, Booking, User
from server import app
from fpdf import FPDF 
import textwrap

def generate_charts():
    with app.app_context():
        # Load all bookings, joining to fetch destination data efficiently
        bookings = Booking.query.all()
        
        if not bookings:
            print("No bookings yet! Add some via booking.html")
            return

        # Extract data
        # ✅ FIX 1: Access destination name via the foreign key relationship
        destinations = [b.destination_obj.name for b in bookings if b.destination_obj]
        totals = [b.total for b in bookings]
        guests = [b.guests for b in bookings]
        # Use booked_at from Booking model for date/timestamp
        dates = [b.booked_at.strftime('%Y-%m') for b in bookings]
        user_ids = [b.user_id for b in bookings]
        # Fetch user names (this is fine, but can be optimized with a join)
        user_names = [User.query.get(uid).name if User.query.get(uid) else "Unknown" for uid in user_ids]

        # Create folder
        os.makedirs('public/analytics', exist_ok=True)
        plt.style.use('default')

        # === 1. BOOKINGS BY DESTINATION (BAR) ===
        dest_count = Counter(destinations)
        plt.figure(figsize=(10, 6))
        bars = plt.bar(dest_count.keys(), dest_count.values(), color='#27ae60', edgecolor='black')
        plt.title('Bookings by Destination', fontsize=16, fontweight='bold', pad=20)
        plt.xlabel('Destination', fontsize=12)
        plt.ylabel('Number of Bookings', fontsize=12)
        plt.xticks(rotation=45, ha='right')
        for bar in bars:
            height = bar.get_height()
            plt.text(bar.get_x() + bar.get_width()/2, height + 0.1, str(int(height)),
                     ha='center', va='bottom', fontweight='bold')
        plt.tight_layout()
        plt.savefig('public/analytics/destination_bar.png', dpi=150, bbox_inches='tight')
        plt.close()
        print("Generated: destination_bar.png")

        # === 2. REVENUE SHARE (PIE) ===
        dest_revenue = {}
        for b in bookings:
            if b.destination_obj:
                # ✅ FIX 2: Access destination name via the foreign key relationship
                dest = b.destination_obj.name
                dest_revenue[dest] = dest_revenue.get(dest, 0) + b.total

        plt.figure(figsize=(9, 9))
        colors = plt.cm.Set3(range(len(dest_revenue)))
        # Handle case where dest_revenue might be empty if all bookings lack destination_obj
        if dest_revenue:
            wedges, texts, autotexts = plt.pie(dest_revenue.values(), labels=dest_revenue.keys(),
                                             autopct='%1.1f%%', startangle=90, colors=colors,
                                             textprops={'fontsize': 11, 'fontweight': 'bold'})
        
        plt.title('Revenue Share by Destination', fontsize=16, fontweight='bold', pad=30)
        plt.axis('equal')
        plt.tight_layout()
        plt.savefig('public/analytics/revenue_pie.png', dpi=150, bbox_inches='tight')
        plt.close()
        print("Generated: revenue_pie.png")

        # === 3. USER ENGAGEMENT (BAR) ===
        user_count = Counter(user_names)
        top_users = user_count.most_common(8)
        names, counts = zip(*top_users)

        plt.figure(figsize=(10, 6))
        bars = plt.bar(names, counts, color='#3498db', edgecolor='black')
        plt.title('Top 8 Most Active Users', fontsize=16, fontweight='bold', pad=20)
        plt.xlabel('User')
        plt.ylabel('Bookings')
        plt.xticks(rotation=45, ha='right')
        plt.grid(True, alpha=0.3, axis='y')
        for bar in bars:
            height = bar.get_height()
            plt.text(bar.get_x() + bar.get_width()/2, height + 0.1, str(int(height)),
                     ha='center', va='bottom', fontweight='bold')
        plt.tight_layout()
        plt.savefig('public/analytics/user_engagement.png', dpi=150, bbox_inches='tight')
        plt.close()
        print("Generated: user_engagement.png")

        # === 4. MONTHLY REVENUE (LINE) ===
        month_revenue = Counter()
        for b in bookings:
            # Using booked_at for the timestamp
            month = b.booked_at.strftime('%Y-%m')
            month_revenue[month] += b.total

        months = sorted(month_revenue.keys())
        revenue = [float(month_revenue[m]) for m in months] # Convert Decimal to float for plotting

        plt.figure(figsize=(11, 6))
        plt.plot(months, revenue, marker='s', color='#e74c3c', linewidth=3, markersize=8, markerfacecolor='white', markeredgewidth=2)
        plt.title('Monthly Revenue Trend', fontsize=16, fontweight='bold', pad=20)
        plt.xlabel('Month')
        plt.ylabel('Revenue ($)')
        plt.grid(True, alpha=0.3)
        if revenue:
            max_rev = max(revenue)
            for i, v in enumerate(revenue):
                plt.text(i, v + max_rev * 0.02, f"${v:,.0f}", ha='center', fontweight='bold', fontsize=11)
        plt.tight_layout()
        plt.savefig('public/analytics/monthly_revenue.png', dpi=150, bbox_inches='tight')
        plt.close()
        print("Generated: monthly_revenue.png")

        # === 5. GUEST DISTRIBUTION (HISTOGRAM) ===
        plt.figure(figsize=(10, 6))
        if guests:
            max_guests = max(guests)
            bins = range(1, max_guests + 2)
            n, bins, patches = plt.hist(guests, bins=bins, color='#9b59b6', edgecolor='black', alpha=0.8, rwidth=0.8)
            plt.title('Guest Group Size Distribution', fontsize=16, fontweight='bold', pad=20)
            plt.xlabel('Number of Guests')
            plt.ylabel('Frequency')
            plt.xticks(bins[:-1])
            plt.grid(True, alpha=0.3, axis='y')
            for i, patch in enumerate(patches):
                height = patch.get_height()
                if height > 0:
                    plt.text(patch.get_x() + patch.get_width()/2, height + 0.1,
                              str(int(height)), ha='center', va='bottom', fontweight='bold')
        else:
            plt.text(0.5, 0.5, "No Guest Data Available", ha='center', va='center', fontsize=14)
            
        plt.tight_layout()
        plt.savefig('public/analytics/guest_histogram.png', dpi=150, bbox_inches='tight')
        plt.close()
        print("Generated: guest_histogram.png")

        # === GENERATE PDF REPORT ===
        generate_pdf_report()
        print("\nAll 5 charts + report.pdf generated in: public/analytics/")

def generate_pdf_report():
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 20)
    pdf.set_text_color(30, 60, 114)
    pdf.cell(0, 15, "Travel & Tourism Analytics Report", ln=1, align='C')
    pdf.set_font("Arial", size=12)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 10, f"Generated on: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}", ln=1, align='C')
    pdf.ln(15)

    charts = [
        ("destination_bar.png", "Bookings by Destination"),
        ("revenue_pie.png", "Revenue Share by Destination"),
        ("user_engagement.png", "Top Active Users"),
        ("monthly_revenue.png", "Monthly Revenue Trend"),
        ("guest_histogram.png", "Guest Group Size Distribution")
    ]

    for filename, title in charts:
        path = f"public/analytics/{filename}"
        if os.path.exists(path):
            pdf.set_font("Arial", 'B', 14)
            pdf.set_text_color(44, 62, 80)
            pdf.cell(0, 10, title, ln=1)
            pdf.ln(5)
            # Adjusting image width to fit page better
            pdf.image(path, x=10, w=190) 
            pdf.ln(15)

    pdf.output("public/analytics/report.pdf")
    print("Generated: report.pdf")

if __name__ == '__main__':
    generate_charts()