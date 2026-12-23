# Copyright (c) 2026, OsamaASidd and contributors
# For license information, please see license.txt

import frappe
from frappe import _


def execute(filters=None):
    filters = frappe._dict(filters or {})
    columns = get_columns()
    data = get_data(filters)
    report_summary = get_report_summary(data)
    return columns, data, None, None, report_summary


def get_columns():
    return [
        {
            "fieldname": "name",
            "label": _("Purchase Invoice"),
            "fieldtype": "Link",
            "options": "Purchase Invoice",
            "width": 180,
        },
        {
            "fieldname": "posting_date",
            "label": _("Date"),
            "fieldtype": "Date",
            "width": 100,
        },
        {
            "fieldname": "supplier",
            "label": _("Supplier"),
            "fieldtype": "Link",
            "options": "Supplier",
            "width": 180,
        },
        {
            "fieldname": "custom_ticket_number",
            "label": _("Ticket Number"),
            "fieldtype": "Data",
            "width": 130,
        },
        {
            "fieldname": "is_return",
            "label": _("Is Return"),
            "fieldtype": "Check",
            "width": 80,
        },
        {
            "fieldname": "bill_no",
            "label": _("Supplier Invoice No"),
            "fieldtype": "Data",
            "width": 150,
        },
        {
            "fieldname": "grand_total",
            "label": _("Grand Total"),
            "fieldtype": "Currency",
            "width": 130,
        },
        {
            "fieldname": "outstanding_amount",
            "label": _("Outstanding"),
            "fieldtype": "Currency",
            "width": 130,
        },
    ]


def get_data(filters):
    ticket_item = frappe.db.get_single_value("TravelApp Config", "ticket_item")

    conditions = ""
    if filters.get("supplier"):
        conditions += " AND pi.supplier = %(supplier)s"
    if filters.get("from_date"):
        conditions += " AND pi.posting_date >= %(from_date)s"
    if filters.get("to_date"):
        conditions += " AND pi.posting_date <= %(to_date)s"

    return frappe.db.sql(
        """
        SELECT
            pi.name                 AS name,
            pi.posting_date         AS posting_date,
            pi.supplier             AS supplier,
            pi.custom_ticket_number AS custom_ticket_number,
            pi.is_return            AS is_return,
            pi.bill_no              AS bill_no,
            pi.grand_total          AS grand_total,
            pi.outstanding_amount   AS outstanding_amount
        FROM
            `tabPurchase Invoice` pi
        WHERE
            pi.docstatus = 1
            AND pi.custom_purchase_invoice_for_ = %(ticket_item)s
            AND pi.name NOT IN (
                SELECT c.purchase_invoice
                FROM `tabSales Invoice Ticket cdt` c
                INNER JOIN `tabSales Invoice` si ON si.name = c.parent
                WHERE c.parenttype = 'Sales Invoice'
                    AND si.docstatus < 2
                    AND c.purchase_invoice IS NOT NULL
                    AND c.purchase_invoice != ''
            )
            {conditions}
        ORDER BY
            pi.posting_date DESC, pi.name DESC
        """.format(conditions=conditions),
        {
            "ticket_item": ticket_item,
            "supplier": filters.get("supplier"),
            "from_date": filters.get("from_date"),
            "to_date": filters.get("to_date"),
        },
        as_dict=True,
    )


def get_report_summary(data):
    count = len(data)
    total = sum((r.get("grand_total") or 0) for r in data)
    return [
        {
            "value": count,
            "label": _("Untagged Tickets"),
            "datatype": "Int",
            "indicator": "Orange" if count else "Green",
        },
        {
            "value": total,
            "label": _("Total Amount"),
            "datatype": "Currency",
            "indicator": "Blue",
        },
    ]
