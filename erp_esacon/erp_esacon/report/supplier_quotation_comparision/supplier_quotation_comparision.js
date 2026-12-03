// Copyright (c) 2025, Accurate Systems and contributors
// For license information, please see license.txt
/* eslint-disable */

frappe.query_reports["Supplier Quotation Comparision"] = {
    "filters": [
        {
            fieldname: "rfq_no",
            label: __("Request For Quotation"),
            fieldtype: "Link",
            width: "80",
            options: "Request for Quotation",
            reqd: 1,
        },
    ],
    
    // Function to get color for supplier index
    get_supplier_color: function(supplierIndex) {
        const supplierColors = [
            "#FF6B6B",  // First supplier - Coral Red
            "#4ECB71",  // Second supplier - Green
            "#4A90E2",  // Third supplier - Blue
            "#F5A623",  // Fourth supplier - Orange
            "#9B51E0",  // Fifth supplier - Purple
            "#50E3C2"   // Sixth supplier - Turquoise
        ];
        return supplierColors[supplierIndex % supplierColors.length];
    },

    formatter: function(value, row, column, data, default_formatter) {
        value = default_formatter(value, row, column, data);
        
        // Check if column belongs to a supplier group
        if (column.fieldname.includes('_')) {
            const supplierMatch = column.fieldname.match(/_([^_]+)$/);
            if (supplierMatch) {
                const supplierName = supplierMatch[1];
                // Calculate supplier index based on column groups of 4
                const supplierIndex = Math.floor(
                    frappe.query_report.columns.findIndex(col => 
                        col.fieldname.includes(supplierName)
                    ) / 4
                );
                
                if (value) {
                    const color = frappe.query_reports["Supplier Quotation Comparision"]
                        .get_supplier_color(supplierIndex);
                    
                    // Create color dot and keep text in default color
                    const colorDot = `<span class="color-dot" style="
                        display: inline-block;
                        width: 8px;
                        height: 8px;
                        border-radius: 50%;
                        background-color: ${color};
                        margin-right: 5px;
                    "></span>`;
                    
                    // Apply bold to numeric values and total price columns without color
                    if (!isNaN(parseFloat(value)) || column.fieldname.startsWith('total_price_')) {
                        value = `${colorDot}<b>${value}</b>`;
                    } else {
                        value = `${colorDot}${value}`;
                    }
                }
            }
        }
        
        // Special formatting for summary rows
        const summaryRows = [
            "Total amount", "Discount", "Freight (Air/Sea)", "15% VAT",
            "Total Value (C&F): In quoted Currency", "Total Value (C&F): In local Currency",
            "Total Job Site Value (DDP)"
        ];
        
        if (summaryRows.includes(row.description)) {
            if (column.fieldname.includes('_') && value) {
                const supplierName = column.fieldname.match(/_([^_]+)$/)[1];
                const supplierIndex = Math.floor(
                    frappe.query_report.columns.findIndex(col => 
                        col.fieldname.includes(supplierName)
                    ) / 4
                );
                const color = frappe.query_reports["Supplier Quotation Comparision"]
                    .get_supplier_color(supplierIndex);
                const colorDot = `<span class="color-dot" style="
                    display: inline-block;
                    width: 8px;
                    height: 8px;
                    border-radius: 50%;
                    background-color: ${color};
                    margin-right: 5px;
                "></span>`;
                value = `${colorDot}<b>${value}</b>`;
            }
        }
        
        return value;
    },

    onload: function(report) {
        frappe.dom.add_styles(`
            .report-container table {
                border-collapse: collapse;
            }
            .report-container th {
                background-color: #f5f5f5;
                font-weight: bold;
                padding: 8px;
                border: 1px solid #ddd;
            }
            .report-container td {
                padding: 8px;
                border: 1px solid #ddd;
            }
            .report-container tr:hover td {
                background-color: #f8f8f8;
            }
            .report-container th[data-fieldname*="_"] {
                border-left: 2px solid #ddd;
            }
        `);
    }
};