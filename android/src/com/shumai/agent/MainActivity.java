package com.shumai.agent;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.view.Window;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Iterator;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * 书脉·读书智能体 Android 外壳（EQ·小阮 同款 WebView 架构）
 * - 本地离线加载 assets/index.html（书脉单文件 H5）
 * - ShumaiNative.request 让页面走原生 HTTPS 网络栈调用大模型，绕开 WebView 跨域限制
 * - 支持网页里的 <input type="file"> 选择 PDF / DOC / 图片等文件
 */
public class MainActivity extends Activity {
    private WebView webView;
    private final ExecutorService io = Executors.newCachedThreadPool();
    private final Handler main = new Handler(Looper.getMainLooper());
    private ValueCallback<Uri[]> fileCallback;
    private static final int REQ_FILE = 1001;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        Window window = getWindow();
        window.setStatusBarColor(Color.parseColor("#F7F3E8"));
        window.setNavigationBarColor(Color.parseColor("#F7F3E8"));
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            int flags = window.getDecorView().getSystemUiVisibility();
            flags |= View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;
            window.getDecorView().setSystemUiVisibility(flags);
        }

        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.parseColor("#F7F3E8"));
        webView = new WebView(this);
        webView.setBackgroundColor(Color.parseColor("#F7F3E8"));
        root.addView(webView, new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.MATCH_PARENT));
        setContentView(root);

        WebSettings s = webView.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(true);
        s.setLoadWithOverviewMode(true);
        s.setUseWideViewPort(true);
        s.setTextZoom(100);
        s.setBuiltInZoomControls(false);
        s.setDisplayZoomControls(false);
        s.setDatabaseEnabled(true);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.LOLLIPOP) {
            s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        }

        webView.addJavascriptInterface(new NativeBridge(), "ShumaiNative");

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (fileCallback != null) fileCallback.onReceiveValue(null);
                fileCallback = callback;
                try {
                    Intent intent = new Intent(Intent.ACTION_GET_CONTENT);
                    intent.addCategory(Intent.CATEGORY_OPENABLE);
                    intent.setType("*/*");
                    String[] accept = params != null ? params.getAcceptTypes() : null;
                    if (accept != null && accept.length > 0 && accept[0] != null && !accept[0].trim().isEmpty()) {
                        // 兼容 accept 里带扩展名 / MIME 混写的情况，统一放开为 */*
                        intent.setType("*/*");
                    }
                    startActivityForResult(Intent.createChooser(intent, "选择书稿文件"), REQ_FILE);
                    return true;
                } catch (ActivityNotFoundException e) {
                    fileCallback = null;
                    return false;
                }
            }
        });

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                String scheme = uri.getScheme();
                if ("http".equals(scheme) || "https".equals(scheme)) {
                    openExternal(uri);
                    return true;
                }
                return false;
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, String url) {
                if (url != null && (url.startsWith("http://") || url.startsWith("https://"))) {
                    openExternal(Uri.parse(url));
                    return true;
                }
                return false;
            }
        });

        webView.loadUrl("file:///android_asset/index.html");
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == REQ_FILE) {
            if (fileCallback != null) {
                Uri[] result = null;
                if (resultCode == RESULT_OK && data != null && data.getData() != null) {
                    result = new Uri[]{ data.getData() };
                }
                fileCallback.onReceiveValue(result);
                fileCallback = null;
            }
            return;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    private void openExternal(Uri uri) {
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, uri));
        } catch (ActivityNotFoundException ignored) { }
    }

    /**
     * 让本地页面通过原生网络栈访问大模型接口，绕开 WebView 跨域（CORS）限制。
     * 只允许 HTTPS；API Key 仅保存在手机本地并直接发往用户填写的服务商。
     */
    private class NativeBridge {
        /** 打开本应用的系统权限设置页，让用户在手机上直接查看/修改应用权限 */
        @JavascriptInterface
        public void openAppSettings() {
            main.post(new Runnable() {
                @Override
                public void run() {
                    try {
                        Intent i = new Intent(android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
                        i.setData(Uri.parse("package:" + getPackageName()));
                        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                        startActivity(i);
                    } catch (Exception e) {
                        try {
                            Intent i2 = new Intent(android.provider.Settings.ACTION_SETTINGS);
                            i2.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                            startActivity(i2);
                        } catch (Exception ignored) { }
                    }
                }
            });
        }

        @JavascriptInterface
        public void request(final String reqId, final String method, final String url,
                            final String headersJson, final String body) {
            io.execute(new Runnable() {
                @Override
                public void run() {
                    int status = 0;
                    String resp = "";
                    HttpURLConnection conn = null;
                    try {
                        if (url == null || !url.startsWith("https://")) {
                            throw new SecurityException("只允许 HTTPS 接口");
                        }
                        URL u = new URL(url);
                        conn = (HttpURLConnection) u.openConnection();
                        conn.setConnectTimeout(20000);
                        conn.setReadTimeout(120000);
                        String reqMethod = "GET".equalsIgnoreCase(method) ? "GET" : ("PUT".equalsIgnoreCase(method) ? "PUT" : "POST");
                        conn.setRequestMethod(reqMethod);
                        conn.setRequestProperty("Accept", "application/json, text/plain, */*");
                        conn.setRequestProperty("Accept-Language", "zh-CN,zh;q=0.9");
                        if (headersJson != null && !headersJson.isEmpty()) {
                            JSONObject h = new JSONObject(headersJson);
                            Iterator<String> it = h.keys();
                            while (it.hasNext()) {
                                String k = it.next();
                                conn.setRequestProperty(k, h.optString(k));
                            }
                        }
                        if (!"GET".equalsIgnoreCase(method) && body != null) {
                            conn.setDoOutput(true);
                            byte[] out = body.getBytes(StandardCharsets.UTF_8);
                            conn.setFixedLengthStreamingMode(out.length);
                            OutputStream os = conn.getOutputStream();
                            os.write(out);
                            os.flush();
                            os.close();
                        }
                        status = conn.getResponseCode();
                        InputStream is = status >= 400 ? conn.getErrorStream() : conn.getInputStream();
                        StringBuilder sb = new StringBuilder();
                        if (is != null) {
                            BufferedReader br = new BufferedReader(new InputStreamReader(is, StandardCharsets.UTF_8));
                            char[] buf = new char[4096];
                            int n;
                            while ((n = br.read(buf)) > 0) sb.append(buf, 0, n);
                            br.close();
                            is.close();
                        }
                        resp = sb.toString();
                    } catch (Exception e) {
                        status = -1;
                        resp = e.getClass().getSimpleName() + ": " + String.valueOf(e.getMessage());
                    } finally {
                        if (conn != null) conn.disconnect();
                    }
                    final int fStatus = status;
                    final String fResp = resp;
                    postJs("window.__smHttpResult(" + JSONObject.quote(reqId) + ","
                            + fStatus + "," + JSONObject.quote(fResp) + ");");
                }
            });
        }

        private void postJs(final String js) {
            main.post(new Runnable() {
                @Override
                public void run() {
                    if (webView != null) webView.evaluateJavascript(js, null);
                }
            });
        }
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onDestroy() {
        io.shutdownNow();
        if (webView != null) {
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }
}