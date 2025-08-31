"""Base test classes for different types of tests."""
import os
import pytest
from pathlib import Path
from typing import Optional, Dict, Any

class BaseTest:
    """Base class for all tests."""
    
    @staticmethod
    def get_test_file_path(filename: str) -> Path:
        """Get the full path to a test file."""
        return Path(__file__).parent / "data" / filename

    @staticmethod
    def read_test_file(filename: str) -> str:
        """Read contents of a test file."""
        path = BaseTest.get_test_file_path(filename)
        with open(path, "r", encoding="utf-8") as f:
            return f.read()

class IntegrationTest(BaseTest):
    """Base class for integration tests."""
    
    @pytest.fixture(autouse=True)
    def setup_integration(self, project_root: Path):
        """Set up integration test environment."""
        self.project_root = project_root
        self.test_data_dir = project_root / "tests" / "data"
        self.test_data_dir.mkdir(parents=True, exist_ok=True)
        
        # Set up any necessary test environment variables
        os.environ["BLOSSOM_ENV"] = "test"
        
        yield
        
        # Clean up test data directory
        for file in self.test_data_dir.glob("*"):
            if file.is_file():
                file.unlink()

class ModelTest(BaseTest):
    """Base class for model/component tests."""
    
    def setup_method(self):
        """Set up test method."""
        self.test_data: Dict[str, Any] = {}
    
    def teardown_method(self):
        """Clean up after test method."""
        self.test_data.clear()
