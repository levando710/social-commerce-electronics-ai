import unittest

from assistant.smalltalk import INTRO, small_talk
import test_knowledge
from test_knowledge import answer, chat


class SmallTalkTests(unittest.TestCase):
    def test_greetings_and_questions_about_the_assistant_get_the_introduction(self):
        for message in ("xin chào", "Hello!", "hi shop", "Chào bạn ạ", "alo", "chào buổi sáng", "bạn là ai?",
                        "Bạn giúp được gì cho tôi?", "chào bạn, bạn có thể làm được những gì", "giúp mình với"):
            with self.subTest(message):
                self.assertEqual(small_talk(message), INTRO)

    def test_thanks_and_goodbye_have_their_own_reply(self):
        for message in ("cảm ơn bạn nhiều", "ok thanks", "tạm biệt nhé"):
            with self.subTest(message):
                self.assertNotIn(small_talk(message), (None, INTRO))

    def test_a_message_that_also_asks_for_something_is_not_small_talk(self):
        for message in ("chào shop, tìm laptop dưới 10 triệu", "hello iphone 13", "giúp mình tìm tai nghe",
                        "bạn giúp mình kiểm tra pin iPhone", "cảm ơn, còn máy nào rẻ hơn không", "chảo chống dính",
                        "laptop", ""):
            with self.subTest(message):
                self.assertIsNone(small_talk(message))


class SmallTalkChatTests(unittest.TestCase):
    setUp = test_knowledge.KnowledgeChatTests.setUp
    client = test_knowledge.KnowledgeChatTests.client

    def test_a_greeting_keeps_the_search_of_the_conversation(self):
        with self.client() as client:
            chat(client, "laptop dell")
            events = chat(client, "xin chào")

            self.assertEqual([name for name, _ in events], ["constraints", "results", "token", "evidence", "done"])
            self.assertEqual(answer(events), INTRO)
            self.assertEqual(events[-1][1], {"mode": "greeting", "warnings": []})
            self.assertEqual({item["name"] for item in chat(client, "ram 16gb")[0][1]},
                             {"category", "brand", "ramGb"})


if __name__ == "__main__":
    unittest.main()
