def describe(customer):
    masked = mask_aadhaar(customer.aadhaar)
    summary = f"No identifiers: {count}"
    return f"Customer: {customer.id}, Aadhaar: {masked}"
