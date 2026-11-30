"""Wispr Flow OAuth PKCE scaffold. Process-local tokens; not production storage."""
import base64, hashlib, secrets, time
from urllib.parse import urlencode
import httpx
from app.core.config import get_settings
_pending={}; _tokens={}
def _b64(data): return base64.urlsafe_b64encode(data).rstrip(b"=").decode()
def begin_oauth(user_id):
 s=get_settings()
 if not s.wisprflow_oauth_client_metadata_url or not s.wisprflow_oauth_redirect_uri: raise ValueError("Configure OAuth client metadata URL and callback URI.")
 state=secrets.token_urlsafe(32); verifier=secrets.token_urlsafe(64); challenge=_b64(hashlib.sha256(verifier.encode()).digest())
 _pending[state]={"user_id":user_id,"verifier":verifier,"created":time.time()}
 params={"response_type":"code","client_id":s.wisprflow_oauth_client_metadata_url,"redirect_uri":s.wisprflow_oauth_redirect_uri,"state":state,"code_challenge":challenge,"code_challenge_method":"S256","scope":s.wisprflow_oauth_scopes,"resource":s.wisprflow_mcp_url}
 return s.wisprflow_oauth_authorization_endpoint+"?"+urlencode(params)
def finish_oauth(state,code):
 s=get_settings(); item=_pending.pop(state,None)
 if not item or time.time()-item["created"]>600: raise ValueError("Invalid or expired state.")
 data={"grant_type":"authorization_code","code":code,"redirect_uri":s.wisprflow_oauth_redirect_uri,"client_id":s.wisprflow_oauth_client_metadata_url,"code_verifier":item["verifier"]}
 with httpx.Client(timeout=15) as c: resp=c.post(s.wisprflow_oauth_token_endpoint,data=data); resp.raise_for_status(); token=resp.json()
 if not token.get("access_token"): raise ValueError("Missing access token.")
 _tokens[item["user_id"]]=token
def token_for(user_id): return _tokens.get(user_id)
def disconnect(user_id): _tokens.pop(user_id,None)
