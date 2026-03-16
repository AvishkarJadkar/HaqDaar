import json
import os
import glob
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

class SchemeDB:
    def __init__(self, db_path: str = None):
        if db_path is None:
             # Default to the schemes folder relative to this file
             base_dir = Path(__file__).parent
             db_path = str(base_dir / "schemes")
             
        self.db_path = db_path
        self.schemes = []
        self._load_schemes()

    def _load_schemes(self):
        """Loads all JSON scheme definitions from the db_path into memory."""
        self.schemes = []
        search_pattern = os.path.join(self.db_path, "**", "*.json")
        for filepath in glob.glob(search_pattern, recursive=True):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    scheme_data = json.load(f)
                    self.schemes.append(scheme_data)
                    logger.debug(f"Loaded scheme: {scheme_data.get('id')}")
            except Exception as e:
                logger.error(f"Failed to load scheme from {filepath}: {e}")
                
        logger.info(f"Loaded {len(self.schemes)} schemes into memory DB")

    def get_all(self):
        return self.schemes
        
    def get_by_id(self, scheme_id: str):
        for s in self.schemes:
            if s.get("id") == scheme_id:
                return s
        return None
