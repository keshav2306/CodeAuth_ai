from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class InventoryItem:
    """Represents an item stored inside a warehouse inventory."""

    sku: str
    name: str
    quantity: int
    unit_price: float


class InventoryManager:
    """Manages warehouse inventory items with safe stock adjustments."""

    def __init__(self) -> None:
        self._items: Dict[str, InventoryItem] = {}

    def add_item(self, item: InventoryItem) -> None:
        """Add a new item or raise an error if the SKU already exists."""
        if item.sku in self._items:
            raise ValueError(f"Item with SKU '{item.sku}' already exists.")
        if item.quantity < 0 or item.unit_price < 0:
            raise ValueError("Quantity and unit price must be non-negative.")
        self._items[item.sku] = item

    def get_item(self, sku: str) -> Optional[InventoryItem]:
        """Retrieve an inventory item by SKU."""
        return self._items.get(sku)

    def total_inventory_value(self) -> float:
        """Calculate the combined monetary value of all stored items."""
        return round(
            sum(item.quantity * item.unit_price for item in self._items.values()),
            2,
        )

    def list_low_stock(self, threshold: int = 5) -> List[InventoryItem]:
        """Return all items whose quantity falls at or below the threshold."""
        return [
            item for item in self._items.values() if item.quantity <= threshold
        ]
