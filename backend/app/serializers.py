from app.models import Item


def serialize_item(item: Item, *, include_phone: bool = False) -> dict:
    """将物品对象转换为包含公开出借人信息的响应数据。

    Args:
        item: 物品 ORM 对象（需已 eager-load owner 关系）。
        include_phone: 是否包含手机号（仅租借流程中需要）。
    """
    data = {
        "id": item.id,
        "name": item.name,
        "category": item.category,
        "type": item.type,
        "description": item.description,
        "price": item.price,
        "deposit": item.deposit,
        "image_url": item.image_url,
        "contact": item.contact,
        "status": item.status,
        "owner_id": item.owner_id,
        "created_at": item.created_at,
        "owner": {
            "id": item.owner.id,
            "name": item.owner.name,
            "credit_score": item.owner.credit_score,
        },
    }
    if include_phone:
        data["owner"]["phone"] = item.owner.phone
    return data
