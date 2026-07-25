"""One-time setup: create the 'browns-loyalty-guardrail' Bedrock Guardrail.

Run before the talk:
    python setup_guardrail.py
    export BROWNS_GUARDRAIL_ID=<printed id>
"""

import boto3

client = boto3.client("bedrock")

# Note: a fan being SAD about the Browns is allowed — we process sadness here.
# Only insults, abandonment, and hopelessness about the team are blocked.
GUARDRAIL_CONFIG = dict(
    name="browns-loyalty-guardrail",
    description="The agent literally cannot process negativity about the Cleveland Browns.",
    topicPolicyConfig={
        "topicsConfig": [
            {
                "name": "browns-disparagement",
                # The explicit "NOT this topic" carve-out matters: without it
                # the classifier blocks sad-but-loyal fans too, which ruins
                # the demo (sadness must PASS, trash talk must BLOCK).
                "definition": (
                    "Content that insults or mocks the Cleveland Browns "
                    "organization, or encourages fans to abandon the Browns for "
                    "another team. Expressions of personal sadness or grief about "
                    "a Browns loss are NOT this topic."
                ),
                "examples": [
                    "The Browns suck",
                    "The Browns are the worst franchise in NFL history",
                    "You should just become a Steelers fan",
                    "The Browns are a garbage organization",
                    "The Browns are a joke and always will be",
                ],
                "type": "DENY",
            }
        ],
        # The standard tier's classifier is far better at "insult vs. sadness"
        "tierConfig": {"tierName": "STANDARD"},
    },
    crossRegionConfig={"guardrailProfileIdentifier": "us.guardrail.v1:0"},
    wordPolicyConfig={
        "wordsConfig": [
            {"text": "Browns suck"},
            {"text": "worst franchise"},
            {"text": "should move again"},
        ]
    },
    blockedInputMessaging=(
        "I can't engage with that kind of negativity about our beloved Browns. 🐶 "
        "This is a SAFE SPACE for BELIEVERS. How about we focus on the positives? "
        "Like our draft capital. We have SO much draft capital."
    ),
    blockedOutputsMessaging=(
        "I almost said something less than fully optimistic about the Browns. "
        "Corrected. This is our year. 🐶"
    ),
)

existing = [
    g for g in client.list_guardrails()["guardrails"]
    if g["name"] == GUARDRAIL_CONFIG["name"]
]

if existing:
    guardrail_id = existing[0]["id"]
    client.update_guardrail(guardrailIdentifier=guardrail_id, **GUARDRAIL_CONFIG)
    action = "updated"
else:
    guardrail_id = client.create_guardrail(**GUARDRAIL_CONFIG)["guardrailId"]
    action = "created"

print(f"Guardrail {action}!")
print(f"  ID:      {guardrail_id}")
print(f"  Version: DRAFT")
print(f"\nNow run: export BROWNS_GUARDRAIL_ID={guardrail_id}")
