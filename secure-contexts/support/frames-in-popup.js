// Appends an about:blank frame and a srcdoc frame to popup's document, and returns whether each is a
// secure context.
async function frames_in_popup(popup) {
  const blank = popup.document.createElement("iframe");
  popup.document.body.append(blank);
  const srcdoc = popup.document.createElement("iframe");
  srcdoc.srcdoc = "<!DOCTYPE html>";
  const loaded = new Promise(resolve => srcdoc.onload = resolve);
  popup.document.body.append(srcdoc);
  await loaded;
  return { blank: blank.contentWindow.isSecureContext, srcdoc: srcdoc.contentWindow.isSecureContext };
}
