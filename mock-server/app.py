"""
Flask Mock Server - Customer Data API
Serves customer data from a JSON file with pagination support.
"""

import json
import os
from flask import Flask, jsonify, request, abort

app = Flask(__name__)

# Load customer data from JSON file
DATA_FILE = os.path.join(os.path.dirname(__file__), "data", "customers.json")


def load_customers():
    """Load customers from the JSON data file."""
    with open(DATA_FILE, "r") as f:
        return json.load(f)


@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    return jsonify({"status": "healthy", "service": "mock-server"}), 200


@app.route("/api/customers", methods=["GET"])
def get_customers():
    """
    Get paginated list of customers.
    Query params:
        - page (int): Page number, default 1
        - limit (int): Items per page, default 10
    """
    customers = load_customers()

    # Parse pagination parameters
    page = request.args.get("page", 1, type=int)
    limit = request.args.get("limit", 10, type=int)

    # Validate pagination parameters
    if page < 1:
        page = 1
    if limit < 1:
        limit = 1
    if limit > 100:
        limit = 100

    total = len(customers)
    start = (page - 1) * limit
    end = start + limit
    paginated_customers = customers[start:end]

    return jsonify({
        "data": paginated_customers,
        "total": total,
        "page": page,
        "limit": limit
    }), 200


@app.route("/api/customers/<string:customer_id>", methods=["GET"])
def get_customer(customer_id):
    """Get a single customer by customer_id."""
    customers = load_customers()

    customer = next(
        (c for c in customers if c["customer_id"] == customer_id),
        None
    )

    if customer is None:
        return jsonify({"error": "Customer not found", "customer_id": customer_id}), 404

    return jsonify({"data": customer}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
