import { countryFlagClass } from "@/lib/country";

export function CountryLabel({
  code,
  name,
}: {
  code: string;
  name?: string;
}) {
  const flag = countryFlagClass(code);
  return (
    <span className="country-label">
      {flag ? <span className={`${flag} country-flag`} aria-hidden="true" /> : null}
      <span>{name || code.toUpperCase()}</span>
    </span>
  );
}
