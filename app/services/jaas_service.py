from datetime import datetime, timedelta, timezone
from pathlib import Path   #used to read private key file 

import jwt  # this is PyJWT library used to construct jwt token (as PyJWT is a library used to encode and decode json web token)

from app.core.config import settings


def generate_jaas_token(
    room_name: str,
    user_id: str,
    name: str,
    email: str,
) -> str:

    # Read private key from secure file
    private_key = Path(
        settings.JAAS_PRIVATE_KEY_PATH
    ).read_text()

    now = datetime.now(timezone.utc)

    payload = {
        "aud": "jitsi",   #means this token is intented for jitsi/jaas

        "iss": "chat", #issuer (it identifies the entity issuing the token )

        "sub": settings.JAAS_APP_ID,  #subject here jaas app id is putted inside jwt.

        "room": room_name,  #this token authorizers the candidate/user for this particular room 

        "nbf": int(now.timestamp()),  #not before the jwt token should not be considered valid before this timestamp , so the token becomes valid approximately at the same moment of generation 

        "exp": int(
            (now + timedelta(hours=2)).timestamp()
        ), #expiry after 2 hrs of creation 

        "context": {
            "user": {
                "id": user_id,
                "name": name,
                "email": email,
                "moderator": False, #explicitly mentioning the candidate is not the moderator
            },  #this contains the additional information of person joining.

            "features": {
                "livestreaming": False,
                "recording": False,
                "transcription": False,
                "outbound-call": False,
                "inbound-call": False,
            }, #the features that we are disabling 

            "room": {
                "regex": False
            }
        }
    }

    headers = {
        "alg": "RS256",

        "kid": (
            f"{settings.JAAS_APP_ID}/"
            f"{settings.JAAS_API_KEY_ID}"
        ),

        "typ": "JWT",
    }

    token = jwt.encode(
        payload,
        private_key,
        algorithm="RS256",
        headers=headers,
    ) #creation of the actual JAAS_JWT 

    return token