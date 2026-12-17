const dateFormatter = new Intl.DateTimeFormat("en-GB", { dateStyle: "long", timeStyle: "short" });

export function formatDate(iso: string): string {
  return dateFormatter.format(new Date(iso));
}
