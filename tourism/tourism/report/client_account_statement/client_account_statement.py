# Copyright (c) 2026, OsamaASidd and contributors
# For license information, please see license.txt

import frappe
from frappe import _


def execute(filters=None):
    filters = frappe._dict(filters or {})
    columns = get_columns()

    # All invoice rows (incl. settled) - used for the customer summary.
    all_rows = get_data(filters)

    # Display only invoices that still carry a balance (receivable or overpaid).
    data = [r for r in all_rows if (r.get("outstanding") or 0) != 0]

    report_summary = get_report_summary(all_rows, filters)

    return columns, data, None, None, report_summary


def get_report_summary(rows, filters):
    """Customer summary cards - only shown when a single customer is selected."""
    party = filters.get("party")
    if not party or isinstance(party, (list, tuple)):
        return None

    total_sales = sum((r.get("invoiced") or 0) for r in rows)
    total_refunded = sum((r.get("credit_note") or 0) for r in rows)
    total_balance = sum((r.get("outstanding") or 0) for r in rows)

    return [
        {
            "value": total_sales,
            "label": _("Total Sales"),
            "datatype": "Currency",
            "indicator": "Blue",
        },
        {
            "value": total_refunded,
            "label": _("Total Refunded"),
            "datatype": "Currency",
            "indicator": "Orange",
        },
        {
            "value": total_balance,
            "label": _("Total Balance"),
            "datatype": "Currency",
            "indicator": "Red" if total_balance > 0 else "Green",
        },
    ]


def get_columns():
    return [
        {
            "fieldname": "posting_date",
            "label": _("Date"),
            "fieldtype": "Date",
            "width": 90
        },
        {
            "fieldname": "voucher_no",
            "label": _("Inv. No"),
            "fieldtype": "Link",
            "options": "Sales Invoice",
            "width": 160
        },
        {
            "fieldname": "description",
            "label": _("Customer"),        # ── Changed from Description to Customer ──
            "fieldtype": "Data",
            "width": 200
        },
        {
            "fieldname": "project",
            "label": _("Project"),         # ── New Project Column ──
            "fieldtype": "Link",
            "options": "Project",
            "width": 150
        },
        {
            "fieldname": "invoiced",
            "label": _("Sale Amt (Net)"),
            "fieldtype": "Currency",
            "width": 120
        },
        {
            "fieldname": "credit_note",
            "label": _("Credit Note"),
            "fieldtype": "Currency",
            "width": 120
        },
        {
            "fieldname": "paid",
            "label": _("Receipt"),
            "fieldtype": "Currency",
            "width": 120
        },
        {
            "fieldname": "advance",
            "label": _("Advance"),
            "fieldtype": "Currency",
            "width": 110
        },
        {
            "fieldname": "total_received",
            "label": _("Total Received"),
            "fieldtype": "Currency",
            "width": 120
        },
        {
            "fieldname": "refund_amount",
            "label": _("Refund Amount"),
            "fieldtype": "Currency",
            "width": 120
        },
        {
            "fieldname": "outstanding",
            "label": _("Balance"),
            "fieldtype": "Currency",
            "width": 120
        },
        {
            "fieldname": "age",
            "label": _("Days Over"),
            "fieldtype": "Int",
            "width": 80
        }
    ]


def get_data(filters):
    # Conditions for the Sales Invoice part
    conditions = ""
    if filters.get("party"):
        conditions += " AND si.customer = %(party)s"
    if filters.get("from_date"):
        conditions += " AND si.posting_date >= %(from_date)s"
    if filters.get("to_date"):
        conditions += " AND si.posting_date <= %(to_date)s"

    report_date = filters.get("report_date") or frappe.utils.today()

    data = frappe.db.sql("""
        SELECT
            si.posting_date                          AS posting_date,
            si.name                                  AS voucher_no,
            si.title                                 AS description,
            si.project                               AS project,
            si.grand_total                           AS invoiced,
            COALESCE(ret.refund_amt, 0)              AS credit_note,
            /* Refund Amount = Journal Entry debits that reference this invoice */
            COALESCE(jref.refund_amt, 0)             AS refund_amount,
            /* Receipt = only the amount allocated to this invoice */
            COALESCE(pay.allocated, 0)               AS paid,
            /* Advance = amount explicitly assigned as advance on this invoice's
               Payment Entry reference rows */
            COALESCE(adv.advance, 0)                 AS advance,
            /* Total Received = allocated + advance */
            (COALESCE(pay.allocated, 0)
                + COALESCE(adv.advance, 0))          AS total_received,
            /* Balance = Sale - Credit Note - Total Received. Goes negative
               (credit) when more was received than the invoice was worth. */
            (si.grand_total
                - COALESCE(ret.refund_amt, 0)
                - COALESCE(pay.allocated, 0)
                - COALESCE(adv.advance, 0))          AS outstanding,
            DATEDIFF(%(report_date)s, si.due_date)   AS age
        FROM
            `tabSales Invoice` si
            LEFT JOIN (
                SELECT return_against,
                       SUM(ABS(grand_total)) AS refund_amt
                FROM `tabSales Invoice`
                WHERE is_return = 1
                    AND docstatus = 1
                    AND return_against IS NOT NULL
                GROUP BY return_against
            ) ret ON ret.return_against = si.name
            LEFT JOIN (
                SELECT jea.reference_name AS inv,
                       SUM(jea.debit_in_account_currency) AS refund_amt
                FROM `tabJournal Entry Account` jea
                INNER JOIN `tabJournal Entry` je ON je.name = jea.parent
                WHERE jea.reference_type = 'Sales Invoice'
                    AND je.docstatus = 1
                    AND jea.debit_in_account_currency > 0
                GROUP BY jea.reference_name
            ) jref ON jref.inv = si.name
            LEFT JOIN (
                SELECT reference_name AS inv,
                       SUM(allocated_amount) AS allocated
                FROM `tabPayment Entry Reference`
                WHERE reference_doctype = 'Sales Invoice'
                    AND docstatus = 1
                GROUP BY reference_name
            ) pay ON pay.inv = si.name
            LEFT JOIN (
                SELECT reference_name AS inv,
                       SUM(custom_advance) AS advance
                FROM `tabPayment Entry Reference`
                WHERE reference_doctype = 'Sales Invoice'
                    AND docstatus = 1
                    AND custom_advance > 0
                GROUP BY reference_name
            ) adv ON adv.inv = si.name
        WHERE
            si.docstatus = 1
            AND si.is_return = 0
            {conditions}
        ORDER BY
            si.posting_date ASC
    """.format(conditions=conditions), {
        "party": filters.get("party"),
        "from_date": filters.get("from_date"),
        "to_date": filters.get("to_date"),
        "report_date": report_date
    }, as_dict=1)

    project_ids = set(row.get("project") for row in data if row.get("project"))
    project_name_map = {}
    if project_ids:
        project_records = frappe.get_all(
            "Project",
            filters={"name": ["in", list(project_ids)]},
            fields=["name", "project_name"],
        )
        for proj in project_records:
            project_name_map[proj.name] = proj.project_name or proj.name

    for row in data:
        project_id = row.get("project", "")
        row["project_display"] = project_name_map.get(project_id, project_id)

    return data