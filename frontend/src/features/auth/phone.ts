/** Strips anything that isn't a digit as the user types, and caps it at 9 — the "+251" country
 * code is shown as a fixed prefix beside the field, never part of what's typed here. */
export function filterPhoneInput(raw: string): string {
  return raw.replace(/\D/g, "").slice(0, 9);
}
