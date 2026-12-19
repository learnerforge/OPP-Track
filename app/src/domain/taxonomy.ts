/** Canonical taxonomy for discovery filters and opportunity labels.
 *
 * Keep this aligned with scripts/opportunity_taxonomy.py and
 * contracts/opportunity.schema.json. Unknown values must remain unknown;
 * the UI must not silently relabel them as Hackathon.
 */
export const OPPORTUNITY_CATEGORIES = [
  "Hackathon",
  "Internship",
  "Certification",
  "Competition",
  "Scholarship",
  "Fellowship",
  "Event",
] as const;

export type OpportunityCategory = (typeof OPPORTUNITY_CATEGORIES)[number];

export const EVENT_FORMATS = [
  "Meetup",
  "Conference",
  "Workshop",
  "Webinar",
  "Bootcamp",
  "Summit",
  "Networking",
  "CareerFair",
  "DemoDay",
  "Other",
] as const;

export type EventFormat = (typeof EVENT_FORMATS)[number];

export const DELIVERY_MODES = ["InPerson", "Online", "Hybrid", "Unknown"] as const;
export type DeliveryMode = (typeof DELIVERY_MODES)[number];

export const COST_TYPES = ["Free", "Paid", "FreeWithOptionalCost", "Unknown"] as const;
export type CostType = (typeof COST_TYPES)[number];

export const REGISTRATION_STATES = [
  "Open",
  "OpensSoon",
  "Closed",
  "Waitlist",
  "Unknown",
] as const;
export type RegistrationState = (typeof REGISTRATION_STATES)[number];

export const TOPIC_LABELS = [
  "AI",
  "GenAI",
  "DataScience",
  "Web",
  "Cloud",
  "Cybersecurity",
  "IoT",
  "Robotics",
  "Space",
  "Startups",
  "OpenSource",
] as const;

export type TopicLabel = (typeof TOPIC_LABELS)[number];

export function isOpportunityCategory(value: unknown): value is OpportunityCategory {
  return typeof value === "string" &&
    (OPPORTUNITY_CATEGORIES as readonly string[]).includes(value);
}

export function isEventFormat(value: unknown): value is EventFormat {
  return typeof value === "string" &&
    (EVENT_FORMATS as readonly string[]).includes(value);
}

/** Display-safe category normalizer. Returns null for unknown labels. */
export function normalizeCategory(value: unknown): OpportunityCategory | null {
  if (typeof value !== "string") return null;
  const key = value.trim().toLowerCase().replace(/&/g, "and").replace(/[^a-z0-9]+/g, " ");
  const aliases: Record<string, OpportunityCategory> = {
    hackathon: "Hackathon",
    hackathons: "Hackathon",
    internship: "Internship",
    internships: "Internship",
    certification: "Certification",
    certificate: "Certification",
    competition: "Competition",
    contest: "Competition",
    challenge: "Competition",
    scholarship: "Scholarship",
    scholarships: "Scholarship",
    fellowship: "Fellowship",
    "research fellowship": "Fellowship",
    event: "Event",
    events: "Event",
    meetup: "Event",
    conference: "Event",
    workshop: "Event",
    webinar: "Event",
    bootcamp: "Event",
    summit: "Event",
    networking: "Event",
    "career fair": "Event",
    "demo day": "Event",
  };
  return aliases[key] ?? null;
}
