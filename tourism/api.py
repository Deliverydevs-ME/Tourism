import frappe
from frappe import _
from frappe.utils import cint

# Purchase Invoice naming series
PI_SERIES_NORMAL = "ACC-PINV-.YYYY.-"
PI_SERIES_RETURN = "ACC-PINV-RET-.YYYY.-"


def set_opportunity_status(opportunity, status):
    """Update an Opportunity's status without triggering its full validation."""
    if opportunity and frappe.db.exists("Opportunity", opportunity):
        frappe.db.set_value("Opportunity", opportunity, "status", status)


def supplier_quotation_on_submit(doc, method=None):
    """When a Supplier Quotation is submitted against an Opportunity, mark the
    Opportunity as 'Supplier Quotations Received'."""
    if doc.get("opportunity"):
        set_opportunity_status(doc.opportunity, "Supplier Quotations Received")


@frappe.whitelist()
def get_linked_sales_invoices(purchase_invoice):
    """Sales Invoices that reference this Purchase Invoice via the ticket child
    tables (Sales Invoice Ticket cdt -> purchase_invoice Data field)."""
    if not purchase_invoice:
        return []

    rows = frappe.db.sql(
        """
        SELECT DISTINCT c.parent AS sales_invoice, c.parentfield
        FROM `tabSales Invoice Ticket cdt` c
        INNER JOIN `tabSales Invoice` si ON si.name = c.parent
        WHERE c.parenttype = 'Sales Invoice'
            AND c.purchase_invoice = %s
            AND si.docstatus < 2
        ORDER BY c.parent
        """,
        purchase_invoice,
        as_dict=True,
    )

    label_map = {
        "custom_ticket_purchase_invoices": _("Ticket"),
        "custom_ticket_return_purchase_invoices": _("Ticket Return"),
    }
    for r in rows:
        r["reference"] = label_map.get(r["parentfield"], r["parentfield"])
    return rows


def payment_entry_validate(doc, method=None):
    """The total Advance assigned across the reference rows must never exceed
    the payment's Unallocated Amount (the money left after allocations)."""
    total_advance = sum((row.get("custom_advance") or 0) for row in (doc.get("references") or []))
    if not total_advance:
        return

    unallocated = doc.get("unallocated_amount") or 0
    # small tolerance for floating point rounding
    if total_advance > unallocated + 0.005:
        frappe.throw(_(
            "Total Advance ({0}) cannot exceed the Unallocated Amount ({1})."
        ).format(
            frappe.utils.fmt_money(total_advance, currency=doc.get("paid_to_account_currency")),
            frappe.utils.fmt_money(unallocated, currency=doc.get("paid_to_account_currency")),
        ))


def purchase_invoice_before_insert(doc, method=None):
    """Auto-select the naming series by invoice type:
    return / debit note (is_return) -> ACC-PINV-RET-.YYYY.- ; otherwise
    ACC-PINV-.YYYY.-. Runs before autoname so the series takes effect.
    """
    if doc.get("is_return"):
        doc.naming_series = PI_SERIES_RETURN
    elif doc.get("naming_series") == PI_SERIES_RETURN:
        # A non-return invoice must not use the return series.
        doc.naming_series = PI_SERIES_NORMAL


## New repo testing
@frappe.whitelist()
def get_suppliers_by_multiple_filters(supplier_group=None, tag=None, city=None, country=None):
	"""
	Returns suppliers matching ALL provided filter conditions (AND logic).
	Uses custom_city field for city filtering.
	Returns list of dicts with supplier name, contact, and email.
	"""
	filters = {"disabled": 0}

	# Handle "null" string from JavaScript
	if supplier_group and supplier_group != "null":
		filters["supplier_group"] = supplier_group

	if city and city != "null":
		filters["custom_city"] = city

	if country and country != "null":
		filters["country"] = country

	# Get suppliers matching the basic filters
	suppliers = frappe.get_all("Supplier", filters=filters, pluck="name")

	# If tag filter is provided, intersect with tagged suppliers
	if tag and tag != "null":
		tagged_suppliers = frappe.get_all(
			"Tag Link",
			filters={"document_type": "Supplier", "tag": ["like", f"%{tag}%"]},
			pluck="document_name"
		)
		# Intersect: keep only suppliers that are in both lists
		suppliers = [s for s in suppliers if s in tagged_suppliers]

	# Fetch contact details for each supplier
	result = []
	for supplier in suppliers:
		contact_info = get_supplier_contact(supplier)
		result.append({
			"supplier": supplier,
			"contact": contact_info.get("contact"),
			"email_id": contact_info.get("email_id")
		})

	return result


@frappe.whitelist()
def get_supplier_contact(supplier):
	"""
	Get contact and email for a supplier from Dynamic Link.
	"""
	if not supplier:
		return {"contact": None, "email_id": None}

	# First check if supplier has a primary contact set
	supplier_doc = frappe.get_value("Supplier", supplier, ["supplier_primary_contact", "email_id"], as_dict=True)
	if supplier_doc and supplier_doc.get("supplier_primary_contact"):
		contact = frappe.get_value("Contact", supplier_doc.supplier_primary_contact, "email_id")
		return {
			"contact": supplier_doc.supplier_primary_contact,
			"email_id": contact or supplier_doc.get("email_id")
		}

	# Otherwise, find contact via Dynamic Link
	contact = frappe.db.sql("""
		SELECT c.name, c.email_id
		FROM `tabContact` c
		JOIN `tabDynamic Link` dl ON dl.parent = c.name
		WHERE dl.link_doctype = 'Supplier' AND dl.link_name = %s
		LIMIT 1
	""", supplier, as_dict=True)

	if contact:
		return {
			"contact": contact[0].name,
			"email_id": contact[0].email_id
		}

	return {"contact": None, "email_id": None}

@frappe.whitelist()
def get_ticket_purchase_invoices(project):
    if not project:
        return {"non_return": [], "return": []}

    config = frappe.get_doc("TravelApp Config", "TravelApp Config")
    ticket_item = getattr(config, "ticket_item", None)
    if not ticket_item:
        return {"non_return": [], "return": []}

    # custom_sales_invoice is only ever set by the (currently disabled)
    # Sales Invoice on_submit hook, so it can't be relied on to tell whether
    # a ticket is already on another invoice. Check directly instead: a
    # Purchase Invoice already sitting in a draft or submitted Sales
    # Invoice's ticket grid must not be offered again.
    used_purchase_invoices = frappe.db.sql("""
        select distinct sitc.purchase_invoice
        from `tabSales Invoice Ticket cdt` sitc
        inner join `tabSales Invoice` si on si.name = sitc.parent
        where si.docstatus < 2 and sitc.purchase_invoice is not null and sitc.purchase_invoice != ''
    """, pluck=True)

    pi_filters = {
        "project": project,
        "custom_sales_invoice": ["is", "not set"],
        "custom_ticket_for": ["!=", "For Staff"],
        "docstatus": ["<", 2],
        "custom_purchase_invoice_for_": ticket_item
    }
    if used_purchase_invoices:
        pi_filters["name"] = ["not in", used_purchase_invoices]

    rows = frappe.get_all(
        "Purchase Invoice",
        filters=pi_filters,
        fields=[
            "name",
            "supplier",
            "custom_passenger",
            "custom_ticket_number",
            "custom_airline",
            "custom_net_fare",
            "custom_route",
            "custom_full_route",
            "custom_sectors",
            "custom_ticket_margin",
            "custom_basic_fare",
            "custom_airline_tax",
            "custom_receivable",
            "custom_payable",
            "custom_income",
            "custom_psfr_amount",
            "custom_psf_amount",
            "custom_wht_amount",
            "custom_commision",
            "custom_penalty__margin",
            "custom_penalty_margin",
            "custom_receivable_return",
            "custom_ticket_remarks",
            "custom_total_fare",
            "custom_taxes1",
            "custom_fare_and_airline",
            "project",
            "custom_receivable_after_sst",
            "custom_receivable_return_without_sst",
            "custom_sst_amount",
            "custom_tour_from",
            "custom_tour_to",
            "is_return"
        ],
        limit_page_length=100,
        order_by="is_return desc, name asc"
    )

    # Group by ticket number *within* each type (return / non-return) separately,
    # so amendment chains still collapse to one row, but a return no longer
    # replaces its original - they now go to two different tables.
    buckets = {0: {}, 1: {}}
    for r in rows:
        ticket = (r.get("custom_ticket_number") or "").strip()
        is_ret = 1 if int(r.get("is_return") or 0) == 1 else 0
        key = ticket if ticket else f"__no_ticket__::{r['name']}"
        buckets[is_ret].setdefault(key, r)

    return {
        "non_return": list(buckets[0].values()),
        "return": list(buckets[1].values()),
    }




@frappe.whitelist()
def sales_invoice_on_submit(doc, method):
    """Triggered on Sales Invoice submit via hooks.py"""
    if not doc.get("custom_ticket_purchase_invoices"):
        return

    for row in doc.custom_ticket_purchase_invoices:
        if row.get("purchase_invoice"):
            try:
                frappe.db.set_value(
                    "Purchase Invoice",
                    row.purchase_invoice,
                    "custom_sales_invoice",
                    doc.name
                )
            except Exception as e:
                frappe.log_error(frappe.get_traceback(), f"Failed to update Purchase Invoice {row.purchase_invoice}")


@frappe.whitelist()
def purchase_invoice_validate(doc, method):
    """
    Enforce that a ticket number has at most one *live* (draft or submitted)
    non-return Purchase Invoice.

    Cancelled invoices (docstatus 2) do NOT count. This is what makes the
    cancel-and-amend flow work: when a ticket invoice is cancelled and amended,
    the cancelled original is ignored, so the amendment is allowed - but a
    genuinely duplicate ticket number still cannot be posted, because any other
    live invoice with the same ticket is caught.
    """
    # Get the configured ticket item code
    ticket_item_code = frappe.db.get_single_value("TravelApp Config", "ticket_item")

    # Only apply this check for invoices marked against the ticket item
    if doc.custom_purchase_invoice_for_ != ticket_item_code:
        return

    ticket_no = (doc.custom_ticket_number or "").strip()
    if not ticket_no:
        return

    # Any other *live* (docstatus < 2), non-return Purchase Invoice that already
    # holds this ticket number. Cancelled invoices - including the amendment's
    # own cancelled original - are excluded by the docstatus filter.
    live_dups = frappe.get_all(
        "Purchase Invoice",
        filters={
            "custom_purchase_invoice_for_": ticket_item_code,
            "custom_ticket_number": ticket_no,
            "docstatus": ["<", 2],
            "is_return": 0,
            "name": ["!=", doc.name],
        },
        pluck="name",
    )

    is_return = getattr(doc, "is_return", False)
    has_return_against = bool(getattr(doc, "return_against", None))

    # A return / debit note is allowed against a single live original invoice.
    if is_return or has_return_against:
        if len(live_dups) > 1:
            frappe.throw(_(
                "Cannot create return: multiple live Purchase Invoices exist "
                "for ticket {0} ({1})."
            ).format(ticket_no, ", ".join(live_dups)))
        return

    # A normal (non-return) invoice must be the only live one for this ticket.
    if live_dups:
        frappe.throw(_(
            "A Purchase Invoice for ticket {0} already exists (Invoice {1})."
        ).format(ticket_no, live_dups[0]))



@frappe.whitelist()
def get_customer_primary_contact_details(contact_person):
    """
    Fetch primary contact details and linked custom fields from the Contact associated with the given Customer.
    """
    if not contact_person:
        return {}

    # Get the Contact linked to the Customer
    contact = frappe.get_doc(
        "Contact",contact_person
    )

    # if not contact_links:
    #     return {}

    # contact_name = contact_links[0].parent
    # contact = frappe.get_doc("Contact", contact_name)

    # Find matching email from 'Contact Email' table inside doc
    email = ""
    if contact.email_ids:
        for row in contact.email_ids:
            if row.parent == contact.name:
                email = row.email_id
                break

    # Find matching phone from 'Contact Phone' table inside doc
    phone = ""
    if contact.phone_nos:
        for row in contact.phone_nos:
            if row.parent == contact.name:
                phone = row.phone
                break

    return {
        "custom_designation": contact.get("designation"),
        "custom_department": contact.get("department"),
        "custom_branch": contact.get("custom_branch"),
        "contact_email": email,
        "contact_mobile": phone
    }