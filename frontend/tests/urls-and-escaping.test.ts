import { describe, expect, it } from 'vitest';
import { apiBaseUrl, apiFileUrl } from '../src/services/apiClient';
import { escapeHtml } from '../src/utils/escapeHtml';

describe('API links and untrusted text', () => {
  it('uses the same API root for requests and report downloads', () => {
    expect(apiBaseUrl).toBe('/api/v1');
    expect(apiFileUrl('/api/v1/reports/download/report-id?format=pdf'))
      .toBe(`${window.location.origin}/api/v1/reports/download/report-id?format=pdf`);
  });

  it('escapes uploaded names before inserting them into HTML', () => {
    expect(escapeHtml('<img src=x onerror="alert(1)"> & report'))
      .toBe('&lt;img src=x onerror=&quot;alert(1)&quot;&gt; &amp; report');
  });
});
