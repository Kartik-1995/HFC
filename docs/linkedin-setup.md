# LinkedIn integration

The content engine uses the **official LinkedIn API** (Organization Post API), not web scraping.

## What you need to enable LinkedIn

1. **LinkedIn API access**
   - Create an app at [LinkedIn Developer Portal](https://www.linkedin.com/developers/apps).
   - Request access to **Marketing API** → **Organization posts** (or **Community Management**).
   - Complete app review if required for production.
   - Obtain an **OAuth 2.0 access token** with `r_organization_social` (or equivalent) scope so you can read organization posts.

2. **Environment variable**
   - Set `LINKEDIN_ACCESS_TOKEN` to your OAuth access token (e.g. in `.env` or your shell).
   - Optional: `HFC_LINKEDIN_MAX_PER_SOURCE` (default `20`) to limit posts per org.

3. **Organization URN per source**
   - Each LinkedIn source needs the organization's URN, e.g. `urn:li:organization:12345678`.
   - You can get this from the API (e.g. organization lookup) or from LinkedIn's URLs/tools.

4. **Register sources in the registry**
   - In `src/ingestion/registry.py`, add (or uncomment) a `Source` with `linkedin_org_urn` set.
   - Example (uncomment and replace `XXXXX` with the real org URN):

   ```python
   reg.add(Source(
       id="linkedin_anthropic",
       name="Anthropic (LinkedIn)",
       domain="AI News",
       tier="tier1",
       publication_type="social",
       linkedin_org_urn="urn:li:organization:XXXXX",
       enabled=True,
   ))
   ```

The pipeline already routes any source with `linkedin_org_urn` to `LinkedInFetcher`; no extra code is required once the token and sources are set.

## API vs scraping

- **Current implementation**: Uses `https://api.linkedin.com/rest` (Organization Post API). This is the supported, ToS-compliant approach.
- **Web scraping**: Scraping linkedin.com with a browser or crawler is against LinkedIn's ToS, is fragile (login, anti-bot, DOM changes), and would require something like Playwright plus session/cookie handling. It is not implemented or recommended; use the API instead.

## References

- [LinkedIn Organization Post API](https://learn.microsoft.com/en-us/linkedin/marketing/integrations/community-management/organizations/organization-post-api)
- [LinkedIn API authentication](https://learn.microsoft.com/en-us/linkedin/shared/authentication/)
