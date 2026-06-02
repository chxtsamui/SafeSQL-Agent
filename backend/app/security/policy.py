FORBIDDEN_KEYWORDS = (
    "delete",
    "update",
    "drop",
    "insert",
    "alter",
    "truncate",
)

SENSITIVE_FIELDS = (
    "phone",
    "email",
    "id_card",
    "password",
    "address",
)

AGGREGATE_FUNCTIONS = (
    "count(",
    "sum(",
    "avg(",
    "min(",
    "max(",
)

DETAIL_FIELDS = (
    "username",
    "full_name",
    "user_id",
    "order_no",
    "product_name",
    "created_at",
    "paid_at",
    "is_paid",
)

IDENTITY_FIELDS = (
    "username",
    "full_name",
)

LOW_RISK_DETAIL_TABLES = {
    "products",
    "channels",
    "orders",
}

LOW_RISK_DETAIL_FIELDS = {
    "product_name",
    "category_name",
    "price",
    "channel_name",
    "channel_code",
    "order_no",
    "user_id",
    "product_id",
    "channel_id",
    "quantity",
    "amount",
    "order_status",
    "paid_at",
    "created_at",
}

ALLOWED_ROLES = {
    "intern",
    "business_analyst",
    "data_admin",
}
