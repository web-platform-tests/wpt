// META: script=/common/utils.js
// META: script=/reporting/resources/report-helper.js

promise_test(async t => {
  const endpoint = '/reporting/resources/report.py';
  // The collector used to replace the first four digits of the report ID
  // with cccc for cookies and dddd for the request count.
  const suffix = token().slice(4);
  const ids = ['cccc' + suffix, 'dddd' + suffix];
  const cookie = 'report_' + token();
  t.add_cleanup(() => {
    document.cookie = `${cookie}=; Path=${endpoint}; Max-Age=0`;
  });

  // Submit both reports before reading back any of the stored data.
  for (const id of ids) {
    document.cookie = `${cookie}=${id}; Path=${endpoint}`;
    const response = await fetch(`${endpoint}?reportID=${id}`, {
      method: 'POST',
      body: JSON.stringify({id}),
    });
    assert_equals(response.status, 200, `Submitting report ${id}`);
  }

  for (const id of ids) {
    const [reports, cookies, count] = await Promise.all([
      pollReports(endpoint, id),
      pollCookies(endpoint, id),
      pollNumResults(endpoint, id),
    ]);
    assert_array_equals(reports.map(report => report.id), [id]);
    assert_equals(cookies[cookie], `[${cookie}=${id}]`);
    assert_equals(count, 1);
  }
}, 'The report collector keeps reports, cookies and request counts separate for each full report ID');
