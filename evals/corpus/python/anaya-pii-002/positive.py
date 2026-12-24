from flask import jsonify


def profile_payload(user):
    return jsonify({"aadhaar": user.aadhaar})


def account_payload(acct):
    return jsonify({"account_number": acct})
