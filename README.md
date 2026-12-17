# Hari Har Catering Management & Billing Software

A local web application built with Python Flask and SQLite.

## Included modules
- Dashboard
- Party/customer account register
- Staff register and monthly salary details
- Event bookings and guest/menu notes
- Invoice creation with discount and configurable tax percentage
- Payment ledger and invoice balance updates
- Business expense register
- Staff attendance
- Salary payment ledger
- Monthly sales and cash summary reports
- Printable invoice

## Installation (Windows)
1. Install Python 3.10 or newer from https://www.python.org/downloads/
2. Extract `Hari_Har_Catering_Software.zip`.
3. Open the extracted folder.
4. In the folder address bar, type `cmd` and press Enter.
5. Run:
   ```bash
   py -m venv .venv
   .venv\\Scripts\\activate
   pip install -r requirements.txt
   py app.py
   ```
6. Open http://127.0.0.1:5000 in your browser.

## First use
1. Add customer/party accounts.
2. Add staff profiles.
3. Create event bookings.
4. Create invoices and record advance payments.
5. Record later payments against the correct invoice to update its balance.
6. Enter expenses, attendance and salary payments.
7. Review reports and print invoices.

## Data and backup
All records are stored in `hari_har.db` in this folder. Stop the app and copy this file regularly to a safe backup location. Do not delete it unless you intend to erase your records.

## Important notes
- This is a local starter system, not a hosted multi-user service. Keep the computer secure.
- It has no login/password protection. Do not expose it to the public internet.
- The tax percentage is configurable; enter only the rate applicable to your business after checking with your accountant.
- This is operational bookkeeping support, not a replacement for professional accounting or GST-compliant invoicing advice.
- Before live business use, test invoice/payment workflows and keep regular backups.
