window.moduleEvaluations = (window.moduleEvaluations || 0) + 1;

if (window.moduleEvaluations === 1) {
  const doc = window.closeTarget;
  doc.open();
  let closing = false;
  let microtaskRanDuringClose = false;
  Promise.resolve().then(() => { microtaskRanDuringClose = closing; });
  const reimport = import(import.meta.url);
  closing = true;
  doc.close();
  closing = false;
  reimport.then(namespace => window.reportResult({
    evaluations: window.moduleEvaluations,
    microtaskRanDuringClose,
    value: namespace.value
  }), error => window.reportResult({ error: String(error) }));
}

export const value = "exported";
