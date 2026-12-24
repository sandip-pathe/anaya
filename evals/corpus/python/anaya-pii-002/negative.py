from flask import jsonify


def get_customer(customer_id):
    customer = repo.find(customer_id)
    return jsonify({"customer_id": customer.id, "email_last4": mask(customer.email)[-4:]})
