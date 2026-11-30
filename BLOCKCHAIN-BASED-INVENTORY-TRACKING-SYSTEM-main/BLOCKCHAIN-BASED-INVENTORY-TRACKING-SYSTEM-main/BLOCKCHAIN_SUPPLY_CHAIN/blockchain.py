
import hashlib
import json
from datetime import datetime, timezone


class Blockchain:
    def __init__(self):
        self.chain = []
        self.create_genesis_block()

    @staticmethod
    def calculate_hash(block_data):
        encoded_data = json.dumps(
            block_data,
            sort_keys=True,
            separators=(",", ":")
        ).encode("utf-8")

        return hashlib.sha256(encoded_data).hexdigest()

    def create_genesis_block(self):
        genesis_data = {
            "index": 0,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "product_id": "GENESIS",
            "event": "Blockchain initialized",
            "location": "System",
            "previous_hash": "0"
        }

        genesis_data["hash"] = self.calculate_hash(genesis_data)
        self.chain.append(genesis_data)

    def add_block(self, product_id, event, location, actor="System"):
        previous_block = self.chain[-1]

        block = {
            "index": len(self.chain),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "product_id": str(product_id),
            "event": str(event),
            "location": str(location),
            "actor": str(actor),
            "previous_hash": previous_block["hash"]
        }

        block["hash"] = self.calculate_hash(block)
        self.chain.append(block)

        return block

    def verify_chain(self):
        for index, block in enumerate(self.chain):
            stored_hash = block.get("hash")

            # Recalculate the hash without the stored hash field.
            block_data = {
                key: value
                for key, value in block.items()
                if key != "hash"
            }

            if stored_hash != self.calculate_hash(block_data):
                return False

            if index == 0:
                if block.get("previous_hash") != "0":
                    return False
            else:
                previous_block = self.chain[index - 1]

                if block.get("previous_hash") != previous_block["hash"]:
                    return False

        return True

    def get_product_history(self, product_id):
        return [
            block for block in self.chain
            if block.get("product_id") == str(product_id)
        ]
