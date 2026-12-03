import frappe
from frappe import _
from datetime import datetime

def execute(filters=None):
    if not filters:
        return [], []
        
    if not filters.get('rfq_no'):
        frappe.throw(_("Please enter RFQ Number"))
        
    columns = get_columns(filters)
    data = get_data(filters)
    return columns, data

def get_columns(filters):
    columns = [
        {
            "fieldname": "description",
            "label": _("Description"),
            "fieldtype": "Data",
            "width": 200
        },
        {
            "fieldname": "item_code",
            "label": _("Item Code"),
            "fieldtype": "Link",
            "options": "Item",
            "width": 140
        },
        {
            "fieldname": "total",
            "label": _("Total"),
            "fieldtype": "Data",
            "width": 100
        },
        {
            "fieldname": "unit",
            "label": _("Unit"),
            "fieldtype": "Data",
            "width": 80
        }
    ]
    
    supplier_quotations = frappe.db.sql("""
        SELECT DISTINCT sq.name, sq.supplier
        FROM `tabSupplier Quotation` sq
        INNER JOIN `tabSupplier Quotation Item` sqi ON sqi.parent = sq.name
        WHERE sqi.request_for_quotation = %s
    """, filters.get('rfq_no'), as_dict=1)
    
    for sq in supplier_quotations:
        columns.extend([
            {
                "fieldname": f"unit_price_{sq.name}",
                "label": _(f"Unit Price ({sq.supplier})"),
                "fieldtype": "Data",
                "width": 250,
                "options": "currency",
                "color": "red"
            },
            {
                "fieldname": f"specification_{sq.name}",
                "label": _(f"Specification ({sq.supplier})"),
                "fieldtype": "Data",
                "width": 120
            },
            {
                "fieldname": f"brand_{sq.name}",
                "label": _(f"Brand ({sq.supplier})"),
                "fieldtype": "Data",
                "width": 100
            },
            {
                "fieldname": f"total_price_{sq.name}",
                "label": _(f"Total Price ({sq.supplier})"),
                "fieldtype": "Data",
                "width": 120,
                "options": "currency"
            }
        ])
    
    return columns

def get_data(filters):
    data = []
    
    rfq_items = frappe.db.sql("""
        SELECT item_code, item_name, qty, uom
        FROM `tabRequest for Quotation Item`
        WHERE parent = %s
    """, filters.get('rfq_no'), as_dict=1)
    
    supplier_quotations = frappe.db.sql("""
        SELECT DISTINCT sq.name, sq.supplier, sq.transaction_date
        FROM `tabSupplier Quotation` sq
        INNER JOIN `tabSupplier Quotation Item` sqi ON sqi.parent = sq.name
        WHERE sqi.request_for_quotation = %s
    """, filters.get('rfq_no'), as_dict=1)
    
    for item in rfq_items:
        row = {
            "description": item.item_name,
            "item_code": item.item_code,
            "total": item.qty or "",
            "unit": item.uom
        }
        
        for sq in supplier_quotations:
            # Try to fetch with potential custom field
            sq_item = frappe.db.sql("""
                SELECT 
                    sqi.rate,
                    sqi.brand as brand,
                    sqi.item_name,
                    sqi.amount
                FROM `tabSupplier Quotation Item` sqi
                WHERE sqi.parent = %s 
                AND sqi.item_code = %s
                AND sqi.request_for_quotation = %s
            """, (sq.name, item.item_code, filters.get('rfq_no')), as_dict=1)
            
            # For debugging
            print(f"Query results for {sq.name}, item {item.item_code}:", sq_item)
            
            if sq_item and len(sq_item) > 0:
                # Also try direct document get to compare
                doc = frappe.get_doc("Supplier Quotation Item", {"parent": sq.name, "item_code": item.item_code})
                print(f"Direct doc brand value for {sq.name}:", doc.get("brand"))
                
                row.update({
                    f"unit_price_{sq.name}": sq_item[0].rate or "",
                    f"specification_{sq.name}": sq_item[0].item_name or "",
                    f"brand_{sq.name}": doc.get("brand") or sq_item[0].brand or "",  # Try both methods
                    f"total_price_{sq.name}": sq_item[0].amount or ""
                })
            else:
                row.update({
                    f"unit_price_{sq.name}": "",
                    f"specification_{sq.name}": "",
                    f"brand_{sq.name}": "",
                    f"total_price_{sq.name}": ""
                })
        
        data.append(row)
    
    data.extend(get_summary_rows(supplier_quotations, filters))
    return data
def get_summary_rows(supplier_quotations, filters):
    summary_rows = []
    
    # Total amount row
    total_row = {"description": "Total amount"}
    for sq in supplier_quotations:
        total = frappe.db.sql("""
            SELECT total FROM `tabSupplier Quotation`
            WHERE name = %s
        """, sq.name, as_dict=1)[0].total
        total_row[f"total_price_{sq.name}"] = total or ""
    summary_rows.append(total_row)
    
    # Discount row
    discount_row = {"description": "Discount"}
    for sq in supplier_quotations:
        discount = frappe.db.get_value("Supplier Quotation", sq.name, "discount_amount") or 0
        discount_row[f"total_price_{sq.name}"] = discount if discount != 0 else ""
    summary_rows.append(discount_row)
    
    # Freight row
    freight_row = {"description": "Freight (Air/Sea)"}
    for sq in supplier_quotations:
        freight = frappe.db.get_value("Supplier Quotation", sq.name, "total_taxes_and_charges") or 0
        freight_row[f"total_price_{sq.name}"] = freight if freight != 0 else ""
    summary_rows.append(freight_row)
    
    # VAT row
    vat_row = {"description": "15% VAT"}
    for sq in supplier_quotations:
        base_total = frappe.db.get_value("Supplier Quotation", sq.name, "base_total") or 0
        vat = base_total * 0.15
        vat_row[f"total_price_{sq.name}"] = vat if vat != 0 else ""
    summary_rows.append(vat_row)
    
    # Total Value rows
    total_value_row = {"description": "Total Value (C&F): In quoted Currency"}
    total_value_local_row = {"description": "Total Value (C&F): In local Currency"}
    for sq in supplier_quotations:
        grand_total = frappe.db.get_value("Supplier Quotation", sq.name, "grand_total") or 0
        total_value_row[f"total_price_{sq.name}"] = grand_total if grand_total != 0 else ""
        total_value_local_row[f"total_price_{sq.name}"] = grand_total if grand_total != 0 else ""
    summary_rows.extend([total_value_row, total_value_local_row])
    
    # Add empty rows for additional information
    additional_rows = [
        {"description": "Customs/Port Duties"},
        {"description": "Clearance & Delivery to Site"},
        {"description": "Total Job Site Value (DDP)"},
        {"description": "Delivery Period"},
        {"description": "Delivery Point"},
        {"description": "Payment"},
        {"description": "Quotation"}
    ]
    summary_rows.extend(additional_rows)
    
    # Date row with actual dates
    date_row = {"description": "Date"}
    for sq in supplier_quotations:
        transaction_date = frappe.db.get_value("Supplier Quotation", sq.name, "transaction_date")
        if transaction_date:
            formatted_date = transaction_date.strftime("%Y-%m-%d")
            date_row[f"total_price_{sq.name}"] = formatted_date
        else:
            date_row[f"total_price_{sq.name}"] = ""
    summary_rows.append(date_row)
    
    return summary_rows