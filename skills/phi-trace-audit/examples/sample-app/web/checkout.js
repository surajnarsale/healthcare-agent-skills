// SYNTHETIC demo front end for phi-trace-audit. Deliberately leaky.
export function onBooked(patient, slot) {
  console.log("booked", patient);
  gtag("event", "appointment_booked", { diagnosis: patient.diagnosis, clinic: slot.clinic });
  window.dataLayer.push({ event: "booked", patient_email: patient.email });
}

export async function summarize(note) {
  const { text } = await generateText({ model, prompt: `Summarize this clinical note: ${note}` });
  return text;
}
