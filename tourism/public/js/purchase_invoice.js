// Show Sales Invoices that reference this Purchase Invoice (via the ticket
// child tables on the Sales Invoice) as a Connections-style dashboard section.
frappe.ui.form.on("Purchase Invoice", {
    refresh(frm) {
        // Render inside the Connections section (frm.dashboard has no `wrapper`)
        const $connections = frm.dashboard.links_area.body;

        // Remove any previously rendered section (refresh can fire repeatedly)
        $connections.find(".tourism-si-refs").remove();

        if (frm.is_new()) return;

        frappe.call({
            method: "tourism.api.get_linked_sales_invoices",
            args: { purchase_invoice: frm.doc.name },
            callback(r) {
                const rows = r.message || [];
                if (!rows.length) return;

                const items = rows
                    .map((d) => {
                        const name = frappe.utils.escape_html(d.sales_invoice);
                        const ref = frappe.utils.escape_html(d.reference || "");
                        const url = "/app/sales-invoice/" + encodeURIComponent(d.sales_invoice);
                        return (
                            '<a href="' + url + '" style="margin-right:12px; white-space:nowrap;">' +
                            name + "</a>" +
                            (ref ? ' <span class="text-muted" style="margin-right:12px;">(' + ref + ")</span>" : "")
                        );
                    })
                    .join(" ");

                const $section = $(
                    '<div class="tourism-si-refs" style="margin:10px 0; padding:8px 0; border-top:1px solid var(--border-color);">' +
                    '<div class="text-muted" style="font-size:11px; text-transform:uppercase; letter-spacing:0.4px; margin-bottom:6px;">' +
                    __("Sales Invoice References") +
                    "</div>" +
                    '<div style="line-height:1.9;">' + items + "</div>" +
                    "</div>"
                );

                $connections.find(".tourism-si-refs").remove();
                $connections.append($section);
                frm.dashboard.links_area.show();
            },
        });
    },
});
