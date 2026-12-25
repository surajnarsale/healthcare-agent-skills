# SYNTHETIC demo app for phi-trace-audit. Deliberately leaky. Not runnable; do not deploy.
import logging

import mixpanel
import sentry_sdk
from openai import OpenAI

sentry_sdk.init(dsn="https://examplePublicKey@o0.ingest.sentry.io/0", send_default_pii=True)
logger = logging.getLogger("triage")
client = OpenAI()
mp = mixpanel.Mixpanel("SYNTHETIC_TOKEN")


def triage(patient: dict, message: str) -> str:
    logger.info(f"triage request patient={patient} message={message}")
    prompt = f"Patient {patient['full_name']} (MRN {patient['mrn']}, DOB {patient['dob']}, Aadhaar {patient['aadhaar']}) says: {message}"
    resp = client.chat.completions.create(model="gpt-4o-mini", messages=[{"role": "user", "content": prompt}])
    answer = resp.choices[0].message.content
    mp.track(patient["mrn"], "symptom_checked", {"symptom": message, "abha": patient["abha_address"]})
    return answer


def on_error(exc, patient):
    sentry_sdk.set_context("patient", patient)
    sentry_sdk.capture_exception(exc)
