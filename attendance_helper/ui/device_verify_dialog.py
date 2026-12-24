# Copyright (c) iGroup China.
# All rights reserved.
"""
新设备安全验证窗口。

@author Kai
@date 2026/12/17 09:56
@description 用本机浏览器完成阿里云滑块，取回 captchaVerifyParam，再填写短信验证码
"""

from __future__ import annotations

import secrets
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable, Optional
from urllib.parse import urlparse

from PySide6.QtCore import QObject, QThread, QTimer, Signal
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QInputDialog,
    QLabel,
    QVBoxLayout,
)

from .theme import apply_dialog_theme

# 与登录页 MessageSafeValidate 一致的阿里云验证码参数
_CAPTCHA_REGION = "cn"
_CAPTCHA_PREFIX = "1jgloq"
_CAPTCHA_SCENE = "1w0ysb3s"

# 滑块页。成功后把参数交回本机回调，不嵌入 Qt 浏览器。
_CAPTCHA_HTML = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<script>
window.AliyunCaptchaConfig = {{region: "{_CAPTCHA_REGION}", prefix: "{_CAPTCHA_PREFIX}"}};
</script>
<script src="https://o.alicdn.com/captcha-frontend/aliyunCaptcha/AliyunCaptcha.js"></script>
</head>
<body style="font-family:sans-serif;margin:16px;">
<p>请完成下方验证。通过后可以回到考勤助手。</p>
<div id="captcha-element"></div>
<button id="captcha-button" style="display:none"></button>
<script>
var bootAttempts = 0;
function boot() {{
  if (!window.initAliyunCaptcha) {{
    if (++bootAttempts > 150) {{
      document.body.innerText = "验证码组件加载超时，请检查网络后刷新页面。";
      fetch("/error/__CALLBACK_TOKEN__", {{
        method: "POST",
        headers: {{"Content-Type": "text/plain;charset=utf-8"}},
        body: "验证码组件加载超时，请检查网络后重试"
      }}).catch(function() {{}});
      return;
    }}
    setTimeout(boot, 200);
    return;
  }}}
  initAliyunCaptcha({{
    SceneId: "{_CAPTCHA_SCENE}",
    mode: "embed",
    element: "#captcha-element",
    button: "#captcha-button",
    success: function(value) {{
      fetch("/done/__CALLBACK_TOKEN__", {{
        method: "POST",
        headers: {{"Content-Type": "text/plain;charset=utf-8"}},
        body: String(value || "")
      }}).then(function() {{
        document.body.innerText = "验证已通过，请回到考勤助手。";
      }});
    }},
    fail: function() {{}},
    getInstance: function() {{
      var attempts = 0;
      var timer = setInterval(function() {{
        var body = document.getElementById("aliyunCaptcha-captcha-body");
        if (body) {{
          body.dispatchEvent(new Event("click"));
          clearInterval(timer);
          return;
        }}
        if (++attempts > 100) {{
          clearInterval(timer);
          document.body.insertAdjacentText("beforeend", " 验证码初始化超时，请刷新页面重试。");
        }}
      }}, 200);
    }}
  }});
}}
boot();
</script>
</body>
</html>
"""

# 把后台线程的弹窗切回界面线程
_invoker: Optional["_UiInvoker"] = None


class _CaptchaCallback:
    """本机只收一次滑块结果，页面也由这里发出。"""

    def __init__(self) -> None:
        self.param = ""
        self.error = ""
        self.token = secrets.token_urlsafe(24)
        self.done = threading.Event()
        self._httpd: Optional[ThreadingHTTPServer] = None
        self.port = 0

    def start(self) -> None:
        """在后台线程监听 127.0.0.1 的随机端口。"""
        holder = self

        class _Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                path = urlparse(self.path).path
                if path != f"/captcha/{holder.token}":
                    self.send_error(404)
                    return
                body = _CAPTCHA_HTML.replace("__CALLBACK_TOKEN__", holder.token).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self) -> None:  # noqa: N802
                path = urlparse(self.path).path
                length = int(self.headers.get("Content-Length", "0") or 0)
                raw = self.rfile.read(length).decode("utf-8", errors="replace")
                if path == f"/done/{holder.token}":
                    holder.param = raw.strip()
                    holder.done.set()
                elif path == f"/error/{holder.token}":
                    holder.error = raw.strip() or "验证码组件加载失败"
                    holder.done.set()
                else:
                    self.send_error(404)
                    return
                self.send_response(204)
                self.end_headers()

            def log_message(self, format: str, *args) -> None:  # noqa: A003
                return

        self._httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.port = int(self._httpd.server_address[1])
        threading.Thread(target=self._httpd.serve_forever, name="CaptchaCallback", daemon=True).start()

    def stop(self) -> None:
        """关掉本机回调。"""
        if self._httpd is not None:
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None


class _UiInvoker(QObject):
    """
    界面线程调度器。

    @author Kai
    @date 2026/11/24 14:50
    @description 登录发生在后台线程时，把滑块和输入框切回主线程
    """

    requested = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self.requested.connect(self._run)

    def _run(self, action: Callable[[], None]) -> None:
        """
        在界面线程执行一次弹窗动作。

        @param action 无参动作
        @author Kai
        @date 2026/11/24 14:50
        """
        action()


class _CaptchaDialog(QDialog):
    """
    新设备滑块验证。

    @author Kai
    @date 2026/12/17 09:56
    @description 打开本机浏览器完成与网页登录相同的阿里云滑块
    """

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("CaptchaDialog")
        apply_dialog_theme(self)
        # 滑块通过后的 captchaVerifyParam
        self.param = ""
        self.error = ""
        self.setWindowTitle("新设备安全验证")
        self.resize(460, 180)
        layout = QVBoxLayout(self)
        intro = QLabel(
            "这台设备还未登记。已经用本机浏览器打开滑块，"
            "完成后短信验证码会发到登录手机。可以关掉浏览器页面再回到这里。"
        )
        intro.setWordWrap(True)
        intro.setObjectName("HintLabel")
        layout.addWidget(intro)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self._callback = _CaptchaCallback()
        self._callback.start()
        captcha_url = f"http://127.0.0.1:{self._callback.port}/captcha/{self._callback.token}"
        # 浏览器启动也可能等待系统默认浏览器进程，不能阻塞 Qt 主线程。
        threading.Thread(
            target=webbrowser.open,
            args=(captcha_url,),
            kwargs={"new": 2},
            name="OpenCaptchaBrowser",
            daemon=True,
        ).start()
        self._timer = QTimer(self)
        self._timer.setInterval(200)
        self._timer.timeout.connect(self._poll)
        self._timer.start()
        self._timeout = QTimer(self)
        self._timeout.setSingleShot(True)
        self._timeout.setInterval(180000)
        self._timeout.timeout.connect(self._on_timeout)
        self._timeout.start()

    def _poll(self) -> None:
        """浏览器把滑块参数送回来后关闭窗口。"""
        if not self._callback.done.is_set():
            return
        self.param = self._callback.param
        self.error = self._callback.error
        self._timer.stop()
        self._timeout.stop()
        self._callback.stop()
        if self.param:
            self.accept()
        else:
            self.reject()

    def _on_timeout(self) -> None:
        """滑块长时间未完成时退出等待，避免登录流程无限挂起。"""
        self.param = ""
        self.error = "滑块验证等待超时，请检查网络后重试"
        self._callback.stop()
        self.reject()

    def reject(self) -> None:  # noqa: D102
        self._timer.stop()
        self._timeout.stop()
        self._callback.stop()
        super().reject()


def install_device_verify_invoker() -> None:
    """
    在界面线程创建弹窗调度器。

    @author Kai
    @date 2026/11/24 14:50
    """
    global _invoker
    _invoker = _UiInvoker()


def collect_captcha_param() -> str:
    """
    用本机浏览器完成滑块，返回网页发短信用的 captchaVerifyParam。

    @return 滑块参数；用户取消时返回空串
    @author Kai
    @date 2026/12/17 09:56
    """

    def ask() -> str:
        dialog = _CaptchaDialog()
        dialog.exec()
        if dialog.error:
            raise RuntimeError(dialog.error)
        return dialog.param

    return str(_on_ui_thread(ask) or "")


def collect_sms_code() -> str:
    """
    让用户填写短信验证码。

    @return 用户输入；取消时返回空串
    @author Kai
    @date 2026/11/24 14:50
    """

    def ask() -> str:
        text, ok = QInputDialog.getText(
            None,
            "新设备安全验证",
            "验证码已发送到登录手机，请输入 6 位短信验证码",
        )
        if not ok:
            return ""
        return str(text or "").strip()

    return str(_on_ui_thread(ask) or "")


def _on_ui_thread(action: Callable[[], str]) -> str:
    """
    保证弹窗发生在界面线程。

    @param action 返回字符串的界面动作
    @return 动作结果
    @author Kai
    @date 2026/11/24 14:50
    """
    app = QApplication.instance()
    if app is None:
        raise RuntimeError("新设备需要安全验证，请在桌面程序里完成")
    if QThread.currentThread() == app.thread():
        return action()
    if _invoker is None:
        raise RuntimeError("新设备需要安全验证，请重新打开桌面程序后再试")
    box: dict[str, object] = {}
    done = threading.Event()

    def wrapped() -> None:
        try:
            box["value"] = action()
        except BaseException as exc:  # noqa: BLE001
            box["error"] = exc
        finally:
            done.set()

    _invoker.requested.emit(wrapped)
    if not done.wait(timeout=180):
        raise TimeoutError("等待安全验证窗口超时，请重试")
    if "error" in box:
        raise box["error"]  # type: ignore[misc]
    return str(box.get("value") or "")
