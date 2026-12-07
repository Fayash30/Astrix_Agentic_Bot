
from app.core.privacy import prepare_public_query


blocked = [
    "Help user@example.com access Teams",
    "Cannot connect to 192.168.1.10",
    "My password: Example123",
    "API_KEY=example-secret",
    "Bearer abc123456789",
    "Cannot access https://private.example.com",
    "VPN server gateway.company.internal",
]

allowed = [
    "How do I reset my password?",
    "Microsoft Teams error CAA20002",
    "How to configure MFA in Outlook?",
    "Windows 11 Wi-Fi troubleshooting",
]

for query in blocked:

    assert prepare_public_query(query) is None
    print(f"PASS: Blocked case {blocked.index(query) + 1}")

for query in allowed:

    assert prepare_public_query(query) == query
    print(f"PASS: Allowed {query}")

assert prepare_public_query(
    "Altrais Solutions VPN troubleshooting"
) == "company VPN troubleshooting"

print("PASS: Company name generalized")

print("\nALL 12 PRIVACY TESTS PASSED")
print("No external API calls made.")
