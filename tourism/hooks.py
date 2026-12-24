app_name = "tourism"
app_title = "Tourism"
app_publisher = "OsamaASidd"
app_description = "Frappe Tourism"
app_email = "osama.ahmed@deliverydevs.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "tourism",
# 		"logo": "/assets/tourism/logo.png",
# 		"title": "Tourism",
# 		"route": "/tourism",
# 		"has_permission": "tourism.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/tourism/css/tourism.css"
# app_include_js = "/assets/tourism/js/tourism.js"

# include js, css files in header of web template
# web_include_css = "/assets/tourism/css/tourism.css"
# web_include_js = "/assets/tourism/js/tourism.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "tourism/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
doctype_js = {
    "Purchase Invoice": "public/js/purchase_invoice.js"
}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "tourism/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "tourism.utils.jinja_methods",
# 	"filters": "tourism.utils.jinja_filters"
# }
jinja = {
    "methods": [
        "tourism.utils.convert_number_to_words"
    ]
}

# Installation
# ------------

# before_install = "tourism.install.before_install"
# after_install = "tourism.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "tourism.uninstall.before_uninstall"
# after_uninstall = "tourism.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "tourism.utils.before_app_install"
# after_app_install = "tourism.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "tourism.utils.before_app_uninstall"
# after_app_uninstall = "tourism.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "tourism.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
# 	"ToDo": "custom_app.overrides.CustomToDo"
# }

override_doctype_class = {
    "Request for Quotation": "tourism.overrides.request_for_quotation.CustomRequestforQuotation"
}

# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
    "Quotation": {
        "on_submit": "tourism.tourism.doctype.costing.utils.quotation_on_submit",
        "on_trash": "tourism.tourism.doctype.costing.utils.quotation_on_trash"
    },
    # "Sales Invoice": {
    #     "on_submit": "tourism.api.sales_invoice_on_submit"
    # },
    "Purchase Invoice": {
        "validate": "tourism.api.purchase_invoice_validate",
        "before_insert": "tourism.api.purchase_invoice_before_insert"
    },
    "Request for Quotation": {
        "on_submit": "tourism.request_for_quotation.on_submit"
    },
    "Payment Entry": {
        "validate": "tourism.api.payment_entry_validate"
    },
    "Supplier Quotation": {
        "on_submit": "tourism.api.supplier_quotation_on_submit"
    },
    "Communication": {
        "after_insert": "tourism.communication.after_insert"
    }
}


# Fixtures
# ---------------
# Version-controlled customizations shipped with the app.
fixtures = [
    {
        "dt": "Property Setter",
        "filters": [
            ["name", "in", [
                "Purchase Invoice-naming_series-options",
                "Employee-grade-fetch_from",
                "Opportunity-status-options",
            ]]
        ],
    },
    {
        "dt": "Custom Field",
        "filters": [["name", "in", [
            "Designation-custom_grade",
            "Payment Entry Reference-custom_advance",
        ]]],
    },
]


# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"tourism.tasks.all"
# 	],
# 	"daily": [
# 		"tourism.tasks.daily"
# 	],
# 	"hourly": [
# 		"tourism.tasks.hourly"
# 	],
# 	"weekly": [
# 		"tourism.tasks.weekly"
# 	],
# 	"monthly": [
# 		"tourism.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "tourism.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
#     "frappe.utils.print_format.download_pdf": "tourism.overrides.pdf_generator.get_pdf_puppeteer"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "tourism.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["tourism.utils.before_request"]
# after_request = ["tourism.utils.after_request"]

# Job Events
# ----------
# before_job = ["tourism.utils.before_job"]
# after_job = ["tourism.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"tourism.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

