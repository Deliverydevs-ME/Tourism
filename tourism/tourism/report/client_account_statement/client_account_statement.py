# Copyright (c) 2026, OsamaASidd and contributors
# For license information, please see license.txt

import frappe
from frappe import _


def execute(filters=None):
    columns = get_columns()
    data = get_data(filters)
    return columns, data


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
            "label": _("Refund Amt"),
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

    # Conditions for the Payment Entry (advance / overpayment) part
    pe_conditions = ""
    if filters.get("party"):
        pe_conditions += " AND pe.party = %(party)s"
    if filters.get("from_date"):
        pe_conditions += " AND pe.posting_date >= %(from_date)s"
    if filters.get("to_date"):
        pe_conditions += " AND pe.posting_date <= %(to_date)s"

    report_date = filters.get("report_date") or frappe.utils.today()

    data = frappe.db.sql("""
        SELECT
            si.posting_date                          AS posting_date,
            si.name                                  AS voucher_no,
            si.title                                 AS description,
            si.project                               AS project,
            si.grand_total                           AS invoiced,
            COALESCE(ret.refund_amt, 0)              AS credit_note,
            (si.grand_total - si.outstanding_amount
                - COALESCE(ret.refund_amt, 0))       AS paid,
            si.outstanding_amount                    AS outstanding,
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
        WHERE
            si.docstatus = 1
            AND si.outstanding_amount <> 0
            {conditions}

        UNION ALL

        /* Unallocated customer payments = advance / overpayment (a credit) */
        SELECT
            pe.posting_date                          AS posting_date,
            pe.name                                  AS voucher_no,
            'Advance / Overpayment'                  AS description,
            NULL                                     AS project,
            0                                        AS invoiced,
            0                                        AS credit_note,
            pe.unallocated_amount                    AS paid,
            (-1 * pe.unallocated_amount)             AS outstanding,
            0                                        AS age
        FROM
            `tabPayment Entry` pe
        WHERE
            pe.docstatus = 1
            AND pe.party_type = 'Customer'
            AND pe.unallocated_amount > 0
            {pe_conditions}

        ORDER BY posting_date ASC
    """.format(conditions=conditions, pe_conditions=pe_conditions), {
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