// TG EAPCET 2025 institute codes for districts. Keep the original API value for filters.
// District spellings: https://www.telangana.gov.in/about/districts/
const districts = new Map(
  Object.entries({
    KGM: "Bhadradri Kothagudem",
    HNK: "Hanumakonda",
    HYD: "Hyderabad",
    JTL: "Jagtial",
    KMR: "Kamareddy",
    KRM: "Karimnagar",
    KHM: "Khammam",
    MHB: "Mahabubabad",
    MBN: "Mahabubnagar",
    MED: "Medak",
    MDL: "Medchal-Malkajgiri",
    NLG: "Nalgonda",
    NPT: "Narayanpet",
    NZB: "Nizamabad",
    PDL: "Peddapalli",
    SRC: "Rajanna Sircilla",
    RR: "Rangareddy",
    SRD: "Sangareddy",
    SDP: "Siddipet",
    SRP: "Suryapet",
    WNP: "Wanaparthy",
    WGL: "Warangal",
    YBG: "Yadadri Bhuvanagiri",
  }),
);

export function districtLabel(value) {
  const code = value.trim().toUpperCase();
  const name = districts.get(code);
  return name ? `${name} (${code})` : value;
}

export function collegeLocation(city, district) {
  const name = districts.get(district.trim().toUpperCase()) ?? district;
  const label = districtLabel(district);
  return city.trim().toLowerCase() === name.toLowerCase()
    ? label
    : `${city}, ${label}`;
}
