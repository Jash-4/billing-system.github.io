from tkinter import *
from tkinter import ttk, messagebox
import sqlite3
import time
import random
import datetime

# try importing win32 print API (optional)
try:
    from win32 import win32api, win32print
    WIN32_AVAILABLE = True
except Exception:
    WIN32_AVAILABLE = False

DB_FILE = "grocery.sqlite"

# --- Database setup ---
conn = sqlite3.connect(DB_FILE)
cur = conn.cursor()

# create tables if they don't exist
cur.execute("""
CREATE TABLE IF NOT EXISTS grocerylist (
    Item_No INTEGER PRIMARY KEY,
    Item_Name TEXT,
    Item_Type TEXT,
    Quantity_Remain INTEGER,
    Item_Cost REAL,
    Expiry_Date TEXT,
    Manufactured_By TEXT
)
""")
cur.execute("""
CREATE TABLE IF NOT EXISTS customer (
    cname TEXT,
    cadd TEXT
)
""")
cur.execute("""
CREATE TABLE IF NOT EXISTS bill (
    cname TEXT,
    cadd TEXT,
    items TEXT,
    total TEXT,
    date TEXT,
    billno TEXT,
    bill TEXT
)
""")
conn.commit()

# --- Utilities ---
def autoincre():
    cur.execute("SELECT MAX(Item_No) FROM grocerylist")
    row = cur.fetchone()
    maxid = row[0] if row and row[0] is not None else 0
    return maxid + 1

def parse_int(s, default=0):
    try:
        return int(s)
    except Exception:
        return default

def parse_float(s, default=0.0):
    try:
        return float(s)
    except Exception:
        return default

def safe_icon(win):
    # If you have 'favicon.ico' in same folder, you can set it; ignore errors
    try:
        win.wm_iconbitmap('favicon.ico')
    except Exception:
        pass

# --- Main application root ---
root = Tk()
root.title("Grocery Stock & Billing")
root.geometry("760x460")
safe_icon(root)

# --- Main UI: Buttons ---
title = Label(root, text="Grocery Stock Management & Billing", font=("Helvetica", 16))
title.pack(pady=8)

btn_frame = Frame(root)
btn_frame.pack(pady=6)

# forward declarations of functions to be defined below
def add_stock_window(): pass
def view_stock_window(): pass
def update_stock_window(): pass
def delete_stock_window(): pass
def billing_window(): pass
def daily_income_window(): pass

Button(btn_frame, text="Add Stock", width=16, command=lambda: add_stock_window()).grid(row=0, column=0, padx=6, pady=6)
Button(btn_frame, text="Update Stock", width=16, command=lambda: update_stock_window()).grid(row=0, column=1, padx=6, pady=6)
Button(btn_frame, text="Delete Stock", width=16, command=lambda: delete_stock_window()).grid(row=0, column=2, padx=6, pady=6)
Button(btn_frame, text="View Stock", width=16, command=lambda: view_stock_window()).grid(row=0, column=3, padx=6, pady=6)
Button(btn_frame, text="Billing", width=16, command=lambda: billing_window()).grid(row=1, column=0, padx=6, pady=6)
Button(btn_frame, text="Daily Income", width=16, command=lambda: daily_income_window()).grid(row=1, column=1, padx=6, pady=6)
Button(btn_frame, text="Exit", width=12, command=root.quit).grid(row=1, column=3, padx=6, pady=6)

# ---------- Add Stock ----------
def add_stock_window():
    win = Toplevel(root)
    win.title("Add Stock")
    safe_icon(win)

    labels = ["Item_No", "Item_Name", "Item_Type", "Quantity_Remain", "Item_Cost", "Expiry_Date (YYYY-MM-DD)", "Manufactured_By"]
    entries = []

    for i, lbl in enumerate(labels):
        Label(win, text=lbl + ":").grid(row=i, column=0, sticky=W, padx=6, pady=4)
        e = Entry(win, width=40)
        e.grid(row=i, column=1, padx=6, pady=4)
        entries.append(e)

    entries[0].insert(0, str(autoincre()))
    entries[0].config(state="readonly")

    def submit_add():
        try:
            item_no = int(entries[0].get())
            name = entries[1].get().strip()
            t = entries[2].get().strip()
            qty = parse_int(entries[3].get().strip())
            cost = parse_float(entries[4].get().strip())
            expiry = entries[5].get().strip()
            manuf = entries[6].get().strip()

            if expiry:
                try:
                    datetime.datetime.strptime(expiry, "%Y-%m-%d")
                except ValueError:
                    messagebox.showerror("Invalid Date", "Expiry date must be YYYY-MM-DD or empty.")
                    return

            cur.execute(
                "INSERT INTO grocerylist (Item_No, Item_Name, Item_Type, Quantity_Remain, Item_Cost, Expiry_Date, Manufactured_By) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (item_no, name, t, qty, cost, expiry, manuf)
            )
            conn.commit()
            messagebox.showinfo("Success", f"Item {item_no} added.")
            win.destroy()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Item number already exists.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    Button(win, text="Submit", width=14, command=submit_add).grid(row=len(labels), column=0, pady=10)
    Button(win, text="Cancel", width=14, command=win.destroy).grid(row=len(labels), column=1, pady=10, sticky=W)

# ---------- View Stock ----------
def view_stock_window():
    win = Toplevel(root)
    win.title("View Stock")
    safe_icon(win)

    cols = ("Item_No","Item_Name","Item_Type","Qty","Cost","Expiry","Manufactured_By")
    tree = ttk.Treeview(win, columns=cols, show="headings", height=18)
    for c in cols:
        tree.heading(c, text=c)
        tree.column(c, width=100 if c!="Item_Name" else 180, anchor=W)
    tree.grid(row=0, column=0, sticky=N+S+E+W)

    scrollbar = ttk.Scrollbar(win, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scrollbar.set)
    scrollbar.grid(row=0, column=1, sticky=N+S)

    def load_rows():
        for r in tree.get_children():
            tree.delete(r)
        cur.execute("SELECT * FROM grocerylist ORDER BY Item_No")
        rows = cur.fetchall()
        for row in rows:
            tree.insert("", END, values=row)

    load_rows()
    Button(win, text="Refresh", command=load_rows).grid(row=1, column=0, pady=8, sticky=W)
    Button(win, text="Close", command=win.destroy).grid(row=1, column=0, pady=8, sticky=E)

# ---------- Update Stock ----------
def update_stock_window():
    win = Toplevel(root)
    win.title("Update Stock - Enter Item_No")
    safe_icon(win)

    Label(win, text="Enter Item_No to update:").grid(row=0, column=0, padx=6, pady=6)
    entry_id = Entry(win)
    entry_id.grid(row=0, column=1, padx=6, pady=6)

    def load_item():
        val = entry_id.get().strip()
        if not val.isdigit():
            messagebox.showerror("Error", "Enter a valid integer Item_No")
            return
        cur.execute("SELECT * FROM grocerylist WHERE Item_No=?", (int(val),))
        row = cur.fetchone()
        if not row:
            messagebox.showerror("Not found", "No item with that Item_No")
            return
        win.destroy()
        open_update_form(row)

    Button(win, text="Load", command=load_item).grid(row=1, column=0, pady=8)
    Button(win, text="Cancel", command=win.destroy).grid(row=1, column=1, pady=8)

def open_update_form(row):
    win = Toplevel(root)
    win.title(f"Update Item {row[0]}")
    safe_icon(win)
    labels = ["Item_No","Item_Name","Item_Type","Quantity_Remain","Item_Cost","Expiry_Date (YYYY-MM-DD)","Manufactured_By"]
    entries = []
    for i, lbl in enumerate(labels):
        Label(win, text=lbl+":").grid(row=i, column=0, sticky=W, padx=6, pady=4)
        e = Entry(win, width=40)
        e.grid(row=i, column=1, padx=6, pady=4)
        entries.append(e)
    for i, val in enumerate(row):
        entries[i].insert(0, str(val))
    entries[0].config(state="readonly")

    def submit_update():
        try:
            item_no = int(entries[0].get())
            name = entries[1].get().strip()
            t = entries[2].get().strip()
            qty = parse_int(entries[3].get().strip())
            cost = parse_float(entries[4].get().strip())
            expiry = entries[5].get().strip()
            manuf = entries[6].get().strip()

            if expiry:
                try:
                    datetime.datetime.strptime(expiry, "%Y-%m-%d")
                except ValueError:
                    messagebox.showerror("Invalid Date", "Expiry date must be YYYY-MM-DD or empty.")
                    return

            cur.execute("""
                UPDATE grocerylist SET Item_Name=?, Item_Type=?, Quantity_Remain=?, Item_Cost=?, Expiry_Date=?, Manufactured_By=? WHERE Item_No=?
            """, (name, t, qty, cost, expiry, manuf, item_no))
            conn.commit()
            messagebox.showinfo("Success", f"Item {item_no} updated.")
            win.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    Button(win, text="Update", width=14, command=submit_update).grid(row=len(labels), column=0, pady=10)
    Button(win, text="Cancel", width=14, command=win.destroy).grid(row=len(labels), column=1, pady=10)

# ---------- Delete Stock ----------
def delete_stock_window():
    win = Toplevel(root)
    win.title("Delete Stock")
    safe_icon(win)
    Label(win, text="Enter Item_No to delete:").grid(row=0, column=0, padx=6, pady=6)
    entry_id = Entry(win)
    entry_id.grid(row=0, column=1, padx=6, pady=6)

    def do_delete():
        val = entry_id.get().strip()
        if not val.isdigit():
            messagebox.showerror("Error", "Enter valid Item_No (integer).")
            return
        item_no = int(val)
        cur.execute("SELECT Item_Name FROM grocerylist WHERE Item_No=?", (item_no,))
        r = cur.fetchone()
        
        if not r:
            messagebox.showerror("Not found", "No such Item_No.")
            return
        if not messagebox.askyesno("Confirm", f"Delete Item {item_no}: {r[0]} ?"):
            return
        cur.execute("DELETE FROM grocerylist WHERE Item_No=?", (item_no,))
        conn.commit()
        messagebox.showinfo("Deleted", f"Item {item_no} deleted.")
        win.destroy()

    Button(win, text="Delete", width=14, command=do_delete).grid(row=1, column=0, pady=8)
    Button(win, text="Cancel", width=14, command=win.destroy).grid(row=1, column=1, pady=8)

# ---------- Billing ----------
def billing_window():
    win = Toplevel(root)
    win.title("Billing")
    safe_icon(win)

    # customer inputs
    Label(win, text="Customer Name:").grid(row=0, column=0, padx=6, pady=4, sticky=W)
    cust_name = Entry(win, width=30)
    cust_name.grid(row=0, column=1, padx=6, pady=4)
    Label(win, text="Address:").grid(row=1, column=0, padx=6, pady=4, sticky=W)
    cust_addr = Entry(win, width=30)
    cust_addr.grid(row=1, column=1, padx=6, pady=4)

    # Treeview to show stock
    cols = ("Item_No","Item_Name","Qty_Remain","Cost","Expiry")
    tree = ttk.Treeview(win, columns=cols, show="headings", height=12)
    for c in cols:
        tree.heading(c, text=c)
        tree.column(c, width=120 if c!="Item_Name" else 220, anchor=W)
    tree.grid(row=2, column=0, columnspan=4, padx=6, pady=6, sticky=N+S+E+W)

    scrollbar = ttk.Scrollbar(win, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scrollbar.set)
    scrollbar.grid(row=2, column=4, sticky=N+S)

    # load stock
    def load_stock():
        for r in tree.get_children():
            tree.delete(r)
        cur.execute("SELECT Item_No, Item_Name, Quantity_Remain, Item_Cost, Expiry_Date FROM grocerylist ORDER BY Item_No")
        for row in cur.fetchall():
            tree.insert("", END, values=row)
    load_stock()

    # cart area
    Label(win, text="Quantity:").grid(row=3, column=0, pady=6, sticky=W)
    qty_entry = Entry(win, width=8)
    qty_entry.grid(row=3, column=1, sticky=W)

    cart = []  # list of dicts: {item_no, name, qty, unit_price, line_total}

    cart_tree = ttk.Treeview(win, columns=("Name","Qty","UnitPrice","Total"), show="headings", height=8)
    for c in ("Name","Qty","UnitPrice","Total"):
        cart_tree.heading(c, text=c)
        cart_tree.column(c, width=120, anchor=W)
    cart_tree.grid(row=4, column=0, columnspan=4, padx=6, pady=6)

    total_var = StringVar(value="0.00")
    Label(win, text="Total: Rs.").grid(row=5, column=0, sticky=E)
    Label(win, textvariable=total_var, font=("Helvetica", 12, "bold")).grid(row=5, column=1, sticky=W)

    def add_to_cart():
        sel = tree.selection()
        if not sel:
            messagebox.showerror("Select", "Select an item from stock.")
            return
        try:
            q = parse_int(qty_entry.get().strip())
            if q <= 0:
                raise ValueError
        except Exception:
            messagebox.showerror("Quantity", "Enter a valid positive integer quantity.")
            return
        vals = tree.item(sel[0])['values']
        item_no, name, available, unit_price, expiry = vals
        if q > int(available):
            messagebox.showerror("Quantity", f"Only {available} units available.")
            return
        line_total = round(q * float(unit_price), 2)
        cart.append({"item_no": item_no, "name": name, "qty": q, "unit": unit_price, "total": line_total})
        refresh_cart()
        qty_entry.delete(0, END)

    def refresh_cart():
        for r in cart_tree.get_children():
            cart_tree.delete(r)
        total = 0.0
        for it in cart:
            cart_tree.insert("", END, values=(it['name'], str(it['qty']), str(it['unit']), str(it['total'])))
            total += float(it['total'])
        total_var.set(str(round(total,2)))

    def remove_cart_item():
        sel = cart_tree.selection()
        if not sel:
            messagebox.showerror("Select", "Select an item from cart to remove.")
            return
        idx = cart_tree.index(sel[0])
        cart.pop(idx)
        refresh_cart()

    def reset_cart():
        cart.clear()
        refresh_cart()

    def save_bill():
        if not cart:
            messagebox.showerror("Cart empty", "Add items to cart before saving.")
            return
        cname = cust_name.get().strip()
        cadd = cust_addr.get().strip()
        if not cname:
            messagebox.showerror("Customer", "Enter customer name.")
            return
        # compute totals and update stock
        items_list = [str(d['item_no']) for d in cart]
        total = sum([d['total'] for d in cart])
        billno = str(random.randint(100,999))
        date_str = time.strftime("%d/%m/%Y")
        # build bill text
        header = "\nSupermarket Management System\n"
        header += "===============================================\n"
        header += f"Bill No: {billno}\nName: {cname}\nAddress: {cadd}\nDate: {date_str}\n"
        header += "-----------------------------------------------\n"
        header += "Product                     Qty   Price\n"
        header += "-----------------------------------------------\n"
        body = ""
        for it in cart:
            body += f"{it['name'][:25]:25s}   {str(it['qty']):>3s}    {str(it['total']):>8s}\n"
        footer = "-----------------------------------------------\n"
        footer += f"Total: Rs. {round(total,2)}\n"
        footer += "===============================================\n"
        bill_text = header + body + footer

        # update DB: decrement Quantity_Remain
        try:
            for it in cart:
                cur.execute("SELECT Quantity_Remain FROM grocerylist WHERE Item_No=?", (it['item_no'],))
                row = cur.fetchone()
                if not row:
                    raise Exception(f"Item {it['item_no']} missing in DB.")
                new_qty = int(row[0]) - int(it['qty'])
                if new_qty < 0:
                    raise Exception(f"Not enough stock for item {it['name']}")
                cur.execute("UPDATE grocerylist SET Quantity_Remain=? WHERE Item_No=?", (new_qty, it['item_no']))
            # insert bill record and customer
            cur.execute("INSERT INTO customer (cname, cadd) VALUES (?, ?)", (cname.lower(), cadd.lower()))
            cur.execute("INSERT INTO bill (cname, cadd, items, total, date, billno, bill) VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (cname, cadd, ",".join(items_list), str(total), date_str, billno, bill_text))
            conn.commit()
        except Exception as e:
            conn.rollback()
            messagebox.showerror("DB error", str(e))
            return

        # write bill to file
        with open("bill.txt", "w", encoding="utf-8") as f:
            f.write(bill_text)

        messagebox.showinfo("Saved", f"Bill saved as bill.txt (Bill No: {billno})")
        reset_cart()
        load_stock()

    def print_bill():
        # uses Windows print if available
        if not WIN32_AVAILABLE:
            messagebox.showinfo("Printing not available", "Printing requires pywin32 on Windows.")
            return
        try:
            win32api.ShellExecute(0, "print", "bill.txt", '/d:"%s"' % win32print.GetDefaultPrinter(), ".", 0)
        except Exception as e:
            messagebox.showerror("Print error", str(e))

    # buttons
    Button(win, text="Add to Cart", width=14, command=add_to_cart).grid(row=3, column=2, padx=6)
    Button(win, text="Remove Selected from Cart", width=22, command=remove_cart_item).grid(row=4, column=4, padx=6)
    Button(win, text="Reset Cart", width=14, command=reset_cart).grid(row=5, column=4, padx=6)
    Button(win, text="Save Bill", width=14, command=save_bill).grid(row=6, column=0, pady=8)
    Button(win, text="Print Bill", width=14, command=print_bill).grid(row=6, column=1, pady=8)
    Button(win, text="Close", width=14, command=win.destroy).grid(row=6, column=3, pady=8)

# ---------- Daily Income ----------
def daily_income_window():
    win = Toplevel(root)
    win.title("Daily Income")
    safe_icon(win)
    today = time.strftime("%d/%m/%Y")
    Label(win, text=f"Date: {today}").grid(row=0, column=0, padx=6, pady=6)
    total = 0.0
    cur.execute("SELECT total, date, billno FROM bill")
    rows = cur.fetchall()
    listbox = Listbox(win, width=60)
    listbox.grid(row=1, column=0, padx=6, pady=6)
    for r in rows:
        if r[1] == today:
            total += float(r[0])
            listbox.insert(END, f"Bill No. {r[2]} : Rs. {r[0]}")
    Label(win, text=f"Today's Total Income: Rs. {round(total,2)}", bg="black", fg="white").grid(row=2, column=0, padx=6, pady=6)
    Button(win, text="Close", command=win.destroy).grid(row=3, column=0, pady=6)

# Start main loop
if __name__ == "__main__":
    root.mainloop()
