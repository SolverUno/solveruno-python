from __future__ import annotations

import unittest

import solveruno
from solveruno import tasks

U = "https://example.com/login"
P = "http://user:pass@203.0.113.10:8080"
A = "Mozilla/5.0"

# builder, slug, required keyword arguments, expected wire object without "type"
CASES = [
    (tasks.RecaptchaV2, "recaptcha-v2", dict(website_url=U, website_key="k"), {"websiteURL": U, "websiteKey": "k"}),
    (tasks.RecaptchaV3, "recaptcha-v3", dict(website_url=U, website_key="k", page_action="login"),
     {"websiteURL": U, "websiteKey": "k", "pageAction": "login"}),
    (tasks.RecaptchaMobile, "recaptcha-mobile", dict(app_package_name="com.example.app", app_key="k", app_action="login"),
     {"appPackageName": "com.example.app", "appKey": "k", "appAction": "login"}),
    (tasks.Hcaptcha, "hcaptcha", dict(website_url=U, website_key="k"), {"websiteURL": U, "websiteKey": "k"}),
    (tasks.Turnstile, "turnstile", dict(website_url=U, website_key="k"), {"websiteURL": U, "websiteKey": "k"}),
    (tasks.GeetestV3, "geetest-v3", dict(website_url=U, gt="g", challenge="c"), {"websiteURL": U, "gt": "g", "challenge": "c"}),
    (tasks.GeetestV4, "geetest-v4", dict(website_url=U, captcha_id="c"), {"websiteURL": U, "captchaId": "c"}),
    (tasks.Funcaptcha, "funcaptcha", dict(website_url=U, website_public_key="k"), {"websiteURL": U, "websitePublicKey": "k"}),
    (tasks.Datadome, "datadome", dict(website_url=U, captcha_url="https://example.com/c", proxy=P, user_agent=A),
     {"websiteURL": U, "captchaUrl": "https://example.com/c", "proxy": P, "userAgent": A}),
    (tasks.CloudflareChallenge, "cloudflare-challenge", dict(website_url=U, proxy=P, user_agent=A),
     {"websiteURL": U, "proxy": P, "userAgent": A}),
    (tasks.AwsWaf, "aws-waf", dict(website_url=U, website_key="k", iv="i", context="c"),
     {"websiteURL": U, "websiteKey": "k", "iv": "i", "context": "c"}),
    (tasks.Mtcaptcha, "mtcaptcha", dict(website_url=U, website_key="k"), {"websiteURL": U, "websiteKey": "k"}),
    (tasks.Akamai, "akamai", dict(website_url=U, proxy=P, user_agent=A), {"websiteURL": U, "proxy": P, "userAgent": A}),
    (tasks.Imperva, "imperva", dict(website_url=U, script_url="https://example.com/s", cookies="a=1", proxy=P),
     {"websiteURL": U, "scriptUrl": "https://example.com/s", "cookies": "a=1", "proxy": P}),
    (tasks.Kasada, "kasada", dict(website_url=U, proxy=P, user_agent=A), {"websiteURL": U, "proxy": P, "userAgent": A}),
    (tasks.ImageToText, "image-to-text", dict(body="aGk="), {"body": "aGk="}),
]


class BuildersTest(unittest.TestCase):
    # T16
    def test_builders(self) -> None:
        self.assertEqual([c[1] for c in CASES], list(solveruno.TASK_TYPES))
        for cls, slug, kwargs, wire in CASES:
            with self.subTest(slug=slug):
                builder = cls(**kwargs)
                self.assertEqual(cls.type, slug)
                params = builder.to_params()
                self.assertEqual(params, {"type": slug, **wire})
                self.assertEqual(next(iter(params)), "type")
                self.assertIsInstance(builder, solveruno.TaskRequest)
                with self.assertRaises(TypeError):
                    cls()  # required fields are required

    def test_tricky_wire_names(self) -> None:
        self.assertEqual(tasks.Turnstile(website_url=U, website_key="k").to_params()["websiteURL"], U)
        self.assertEqual(tasks.RecaptchaV2(website_url=U, website_key="k", data_s="s").to_params()["dataS"], "s")
        fun = tasks.Funcaptcha(website_url=U, website_public_key="k", funcaptcha_api_js_subdomain="x.example.com")
        self.assertEqual(fun.to_params()["funcaptchaApiJSSubdomain"], "x.example.com")
        img = tasks.ImageToText(body="aGk=", case_sensitive=True, min_length=4)
        self.assertEqual(img.to_params(), {"type": "image-to-text", "body": "aGk=", "case": True, "minLength": 4})
        self.assertEqual(
            tasks.GeetestV3(website_url=U, gt="g", challenge="c", geetest_api_server_subdomain="api.example.com")
            .to_params()["geetestApiServerSubdomain"],
            "api.example.com",
        )
        self.assertEqual(
            tasks.Imperva(website_url=U, script_url="s", cookies="c", proxy=P, reese84_endpoint="r")
            .to_params()["reese84Endpoint"],
            "r",
        )

    def test_image_from_bytes(self) -> None:
        img = tasks.ImageToText.from_bytes(b"hi", comment="enter the text")
        self.assertEqual(img.to_params(), {"type": "image-to-text", "body": "aGk=", "comment": "enter the text"})

    def test_task_type_enum(self) -> None:
        self.assertEqual(len(solveruno.TaskType), 16)
        self.assertEqual(solveruno.TaskType.AWS_WAF, "aws-waf")
        self.assertEqual(str(solveruno.TaskType.IMAGE_TO_TEXT), "image-to-text")


if __name__ == "__main__":
    unittest.main()
