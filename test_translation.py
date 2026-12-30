import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from google.cloud import translate_v3
import setup_cloud
import translation
import offline


class HinglishTest(unittest.TestCase):
    def test_descriptions_without_network(self):
        with patch("translation._try_deep", side_effect=AssertionError), \
                patch("translation._request", side_effect=AssertionError):
            self.assertEqual(translation.translate("vo ek bevkuf ldka hai tum nhi janti ho", "en"),
                             "He is a foolish boy. You don't know that.")
            self.assertEqual(translation.translate("woh ek samajhdar ldki thi", "en"),
                             "She was a sensible girl.")
            self.assertIsNone(translation._description("वह एक अच्छा लड़का है और गाता है"))

    def test_mixed_conversation(self):
        for text, expected in [
            ("tum glt ho", "तुम गलत हो"),
            ("tm glt nhi ho", "तुम गलत नहीं हो"),
            ("kal office me meeting hai. Please call me later.", "कल office में meeting है. Please call me later."),
            ("mujhe kahani likhne ka shauk hai", "मुझे कहानी लिखने का शौक है"),
            ("kal hum movie dekhne jayenge", "कल हम movie देखने जाएँगे"),
            ("agar tum free ho to mujhe call karna", "अगर तुम free हो तो मुझे call करना"),
            ("tum kya sochti ho", "तुम क्या सोचती हो?"),
            ("please wait for me, mai aa rha hu", "please wait for me, मैं आ रहा हूँ"),
        ]:
            self.assertEqual(translation._prepare(text), (expected, "hi"))

    def test_knowledge_questions(self):
        with patch("translation._try_deep", side_effect=AssertionError), \
                patch("translation._request", side_effect=AssertionError):
            for text in ("tum kya janti ho uske bare me?", "तुम क्या janti हो uske bare me?",
                         "tum uske baare mein kya jaante ho", "तुम उसके बारे में क्या जानती हो?"):
                self.assertEqual(translation.translate(text, "en"), "What do you know about them?")
            self.assertEqual(translation.translate("aap mere bare me kya jante hain", "en"),
                             "What do you know about me?")
            self.assertEqual(translation.translate("tum kya janti ho uske bare me?", "hi"),
                             "तुम क्या जानती हो उसके बारे में?")
            self.assertEqual(translation.translate("tum pagl ho ghar kyu nhi gye?", "hi"),
                             "तुम पागल हो घर क्यों नहीं गए?")
            self.assertEqual(translation._prepare("Tell me about the bare minimum")[0],
                             "Tell me about the bare minimum")

    def test_dusht_in_context(self):
        for text in ("tum dust ho", "tum dhust ho", "Tum dusht ho"):
            self.assertEqual(translation._prepare(text), ("तुम दुष्ट हो", "hi"))
            self.assertEqual(offline._source(text, "en"), ("तुम दुष्ट हो", "hi"))
        self.assertEqual(translation._prepare("aap bahut dust hain!"), ("आप बहुत दुष्ट हैं!", "hi"))
        for text in ("dust", "you are dusty", "dust the table", "My name is Anjali", "Please call me tomorrow"):
            self.assertEqual(translation._prepare(text)[0], text)

        self.assertIn("dust allergy", translation._prepare("tum dust allergy se pareshan ho")[0])

    def test_short_forms_in_unseen_sentences(self):
        for message, expected in [
            ("tm kl ghr kb aaoge", "तुम कल घर कब आओगे?"),
            ("mjhe bhut bhook lgi h", "मुझे बहुत भूख लगी है"),
            ("muje tumhari yad aa rhi h", "मुझे तुम्हारी याद आ रही है"),
            ("मुझे tumse baat krni hai", "मुझे तुमसे बात करनी है"),
            ("kal @tm ko https://example.org/kr bhej dena", "कल @tm को https://example.org/kr भेज देना"),
            ("aapne khana khaya?", "आपने खाना खाया?"),
            ("tm kha ho", "तुम कहाँ हो?"),
            ("tumne khana kha liya", "तुमने खाना खा लिया"),
            ("m apse bat krna chahta hu", "मैं आपसे बात करना चाहता हूँ"),
            ("tmne kabhi pahaadon mein baarish dekhi hai", "तुमने कभी पहाड़ों में बारिश देखी है"),
        ]:
            with self.subTest(message=message):
                self.assertEqual(translation._prepare(message), (expected, "hi"))
                self.assertEqual(offline._source(message, "en"), (expected, "hi"))

    @patch("offline.available", return_value=True)
    def test_offline_hinglish(self, available):
        self.assertEqual(offline.translate("मेरा दोस्त घर पर है।", "hi", "hi-Latn"), "mera dost ghar par hai.")
        with patch("offline._infer", return_value="कल मुझे स्कूल जाना है।") as infer:
            self.assertEqual(offline.translate("I have to go to school tomorrow.", "en", "hi-Latn"),
                             "kal mujhe school jana hai.")
            infer.assert_called_once_with("I have to go to school tomorrow.", "en", "hi")


class DeepTranslatorTest(unittest.TestCase):
    def test_mixed_language_routing(self):
        answers = {"en":"There is a meeting tomorrow.", "gu":"કાલે મીટિંગ છે.",
                   "fr":"Il y a une réunion demain.", "mr":"उद्या बैठक आहे.",
                   "pa":"ਕੱਲ੍ਹ ਮੀਟਿੰਗ ਹੈ।", "bn":"কাল মিটিং আছে।",
                   "ta":"நாளை கூட்டம் உள்ளது.", "te":"రేపు సమావేశం ఉంది."}
        for target, output in answers.items():
            self.provider.return_value.translate.return_value = output
            self.assertEqual(translation.translate("kal meeting hai", target), output)
            self.provider.assert_called_with(source="hi", target=target)
            self.provider.return_value.translate.assert_called_with("कल meeting है")
        self.provider.return_value.translate.return_value = "कल बैठक है।"
        self.assertEqual(translation.translate("kal meeting hai", "hi"), "कल बैठक है।")
        self.provider.assert_called_with(source="en", target="hi")
        self.provider.return_value.translate.assert_called_with(answers["en"])

    def test_wrong_script_retries(self):
        self.provider.return_value.translate.return_value = "Home » Movie Dekhne"
        self.fallback.return_value = ("કાલે આપણે ફિલ્મ જોવા જઈશું.", "", "hi")
        self.assertEqual(translation.translate("kal hum movie dekhne jayenge", "gu"),
                         "કાલે આપણે ફિલ્મ જોવા જઈશું.")
        self.fallback.assert_called_once_with("कल हम movie देखने जाएँगे", "hi", "gu")

    def setUp(self):
        self.enterContext(patch.object(translation, "uses_cloud", return_value=False))
        self.enterContext(patch.object(translation, "_deep_retry_after", 0))
        self.provider = self.enterContext(patch.object(translation, "GoogleTranslator"))
        self.fallback = self.enterContext(patch.object(translation, "_request"))
        self.addCleanup(translation._deep_translate.cache_clear)

    def test_free_form_and_language_change(self):
        text = "Please bring my jacket before the rain starts."
        self.provider.return_value.translate.side_effect = ["Apporte ma veste.", "Trae mi chaqueta."]
        for lang, expected in [("fr", "Apporte ma veste."), ("es", "Trae mi chaqueta.")]:
            self.assertEqual(translation.translate(text, lang), expected)
            self.provider.assert_called_with(source="auto", target=lang)
            self.provider.return_value.translate.assert_called_with(text)
        self.assertEqual(translation.translate(text, "es"), "Trae mi chaqueta.")
        self.assertEqual(self.provider.call_count, 2)
        self.fallback.assert_not_called()

    def test_rate_limit_falls_back_and_pauses(self):
        self.provider.return_value.translate.side_effect = translation.TooManyRequests()
        self.fallback.return_value = ("Tell me", "", "hi")
        self.assertEqual(translation.translate("tum btao", "en"), "Tell me")
        self.fallback.assert_called_once_with("तुम बताओ", "hi", "en")
        translation.translate("Just another sentence", "fr")
        self.assertEqual(self.provider.call_count, 1)
        self.assertEqual(self.fallback.call_count, 2)


class SetupTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(setup_cloud.os.environ, GOOGLE_CLOUD_PROJECT=""))
        self.enterContext(patch("builtins.print"))
        self.enterContext(patch("setup_cloud.login"))
        self.enterContext(patch("setup_cloud.projects", return_value=["demo-project"]))
        self.file = Path(self.enterContext(TemporaryDirectory())) / "cloud-project.txt"
        self.enterContext(patch.object(translation, "_project_file", self.file))

    def test_choice_saved_after_success(self):
        with patch("builtins.input", side_effect=["1", "y"]), patch.object(
                translation, "_cloud_translate", return_value="Hello world") as translate:
            setup_cloud.configure()
        self.assertEqual(translate.call_args.args[0], "demo-project")
        self.assertEqual(self.file.read_text(), "demo-project")

    def test_failed_test_preserves_settings(self):
        self.file.write_text("previous-project")
        with patch("builtins.input", side_effect=["1", "y"]), patch.object(
                translation, "_cloud_translate", side_effect=RuntimeError), self.assertRaises(RuntimeError):
            setup_cloud.configure()
        self.assertEqual(self.file.read_text(), "previous-project")


class CloudTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(translation, "_project", "sample-project"))
        self.client = self.enterContext(patch.object(translation, "_cloud_client")).return_value
        self.addCleanup(translation._cloud_translate.cache_clear)

    def test_auto_detection_and_target_changes(self):
        text = "हमारी वेबसाइट में आपका स्वागत है।"
        answers = {"mr": "आमच्या वेबसाइटवर आपले स्वागत आहे.", "en": "Welcome to our website."}

        def respond(request, timeout, retry):
            req = translate_v3.TranslateTextRequest(**request)
            self.assertEqual(req.parent, "projects/sample-project/locations/global")
            self.assertEqual(req.mime_type, "text/plain")
            self.assertFalse(req.source_language_code)
            self.assertEqual(list(req.contents), [text])
            return translate_v3.TranslateTextResponse(
                translations=[{"translated_text": answers[req.target_language_code]}])

        self.client.translate_text.side_effect = respond
        for target in ("mr", "en", "mr"):
            self.assertEqual(translation.translate(text, target), answers[target])
        self.assertEqual(self.client.translate_text.call_count, 2)

    def test_private_failure_can_retry(self):
        self.client.translate_text.side_effect = [RuntimeError("private message"),
            translate_v3.TranslateTextResponse(translations=[{"translated_text": "Bonjour"}])]
        with self.assertLogs("translation") as log, patch.object(translation, "_request") as legacy:
            self.assertIsNone(translation.translate("Hello", "fr"))
            legacy.assert_not_called()
        self.assertNotIn("private message", str(log.output))
        self.assertEqual(translation.translate("Hello", "fr"), "Bonjour")

    def test_roman_output(self):
        with patch.object(translation, "_request", return_value=("नमस्ते", "namaste", "en")):
            self.assertEqual(translation.translate("Hello", "hi-Latn"), "namaste")
        self.client.translate_text.assert_not_called()
