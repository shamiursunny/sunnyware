export default {
  async fetch(request, env, ctx) {
    // Canonical domain redirect: www -> apex
    const _reqUrl = new URL(request.url);
    if (_reqUrl.hostname === "www.sunnyware.app") {
      _reqUrl.hostname = "sunnyware.app";
      return Response.redirect(_reqUrl.toString(), 301);
    }

    const TARGET_HOST = "shamiur-sunnyware.hf.space";
    const PUBLIC_HOST = "sunnyware.app";

    const url = new URL(request.url);
    url.hostname = TARGET_HOST;

    const newRequest = new Request(url.toString(), {
      method: request.method,
      headers: request.headers,
      body: request.body,
      redirect: 'manual'
    });

    newRequest.headers.set("Host", TARGET_HOST);
    newRequest.headers.set("X-Forwarded-Host", PUBLIC_HOST);
    newRequest.headers.set("X-Forwarded-Proto", "https");

    const response = await fetch(newRequest);
    const newResponse = new Response(response.body, response);

    newResponse.headers.delete('Content-Security-Policy');
    newResponse.headers.delete('X-Content-Security-Policy');
    newResponse.headers.delete('X-WebKit-CSP');

    let location = newResponse.headers.get("location");
    if (location) {
        let newLocation = location.replace(`https://${TARGET_HOST}`, `https://${PUBLIC_HOST}`);
        if (newLocation.includes('/app/') || newLocation.endsWith('/app')) {
            newLocation = newLocation.replace('/app/', '/ui').replace('/app', '/ui');
        }
        newResponse.headers.set("location", newLocation);
    }

    const setCookie = newResponse.headers.get("set-cookie");
    if (setCookie) {
      const newCookie = setCookie
        .replace(/Domain=shamiur-sunnyware\.hf\.space/gi, `Domain=.${PUBLIC_HOST}`)
        .replace(/Secure/gi, 'Secure; SameSite=None');
      newResponse.headers.set("set-cookie", newCookie);
    }

    return newResponse;
  }
};