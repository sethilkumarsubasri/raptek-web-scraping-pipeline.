import unittest
from src.scraper import parse_book_cards, write_outputs
from pathlib import Path
import tempfile
import json

SAMPLE_HTML = """
<ol>
 <li><article class="product_pod">
  <p class="star-rating Three"></p>
  <h3><a href="../sample-book_1/index.html" title="Sample Book">Sample...</a></h3>
  <p class="price_color">£12.99</p>
  <p class="instock availability">In stock (5 available)</p>
 </article></li>
</ol>
"""

class ScraperTests(unittest.TestCase):
    def test_parse_book_card(self):
        rows = parse_book_cards(SAMPLE_HTML, "https://books.toscrape.com/catalogue/page-1.html")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "Sample Book")
        self.assertEqual(rows[0]["price_gbp"], 12.99)
        self.assertEqual(rows[0]["rating"], 3)
        self.assertIn("In stock", rows[0]["availability"])

    def test_write_outputs_and_report(self):
        rows = parse_book_cards(SAMPLE_HTML, "https://books.toscrape.com/catalogue/page-1.html")
        with tempfile.TemporaryDirectory() as temp:
            report = write_outputs(rows, Path(temp))
            self.assertEqual(report["total_books"], 1)
            self.assertTrue((Path(temp) / "books.csv").exists())
            self.assertTrue((Path(temp) / "books.json").exists())
            saved = json.loads((Path(temp) / "summary_report.json").read_text())
            self.assertEqual(saved["average_rating"], 3)

if __name__ == "__main__":
    unittest.main()
