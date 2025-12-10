from abc import ABC, abstractmethod
from typing import List, Optional

class Product:
    def __init__(self, name: str, price: float, url: str, pharmacy: str, image_url: Optional[str] = None):
        self.name = name
        self.price = price
        self.url = url
        self.pharmacy = pharmacy
        self.image_url = image_url

    def to_dict(self):
        return {
            "Nome": self.name,
            "Preço": f"R$ {self.price:.2f}".replace('.', ','),
            "Farmácia": self.pharmacy,
            "Link": self.url,
            "Imagem": self.image_url
        }

class PharmacyScraper(ABC):
    @abstractmethod
    async def search(self, query: str) -> List[Product]:
        """
        Searches for a product in the pharmacy.
        
        Args:
            query: The search term (e.g., medicine name).
            
        Returns:
            A list of Product objects found.
        """
        pass
