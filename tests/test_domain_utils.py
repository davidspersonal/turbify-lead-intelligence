import unittest

from utils.domains import is_valid_domain, normalize_domain


class TestNormalizeDomain(unittest.TestCase):

    def test_strips_scheme_path_port_and_case(self):
        self.assertEqual(
            normalize_domain("HTTPS://Example.COM:8080/about?x=1#top"),
            "example.com"
        )

    def test_strips_leading_www(self):
        self.assertEqual(normalize_domain("www.example.com"), "example.com")

    def test_keeps_real_subdomains(self):
        self.assertEqual(normalize_domain("shop.example.com"),
                         "shop.example.com")

    def test_same_site_written_differently_matches(self):
        forms = ["example.com", "https://example.com/",
                 "http://www.example.com", " EXAMPLE.com "]
        self.assertEqual({normalize_domain(f) for f in forms},
                         {"example.com"})

    def test_empty_input(self):
        self.assertEqual(normalize_domain(""), "")
        self.assertEqual(normalize_domain(None), "")

    def test_validation(self):
        self.assertTrue(is_valid_domain("example.com"))
        self.assertTrue(is_valid_domain("a-b.co.uk"))
        self.assertFalse(is_valid_domain("notadomain"))
        self.assertFalse(is_valid_domain("bad domain.com"))
        self.assertFalse(is_valid_domain(""))


if __name__ == "__main__":
    unittest.main()
