import threading

from kivy.app import App
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from skaner import skaner_qil


class NexiaSkaner(App):
    def build(self):
        self.title = "Nexia skaner"
        ildiz = BoxLayout(orientation="vertical", padding=10, spacing=10)

        qator = BoxLayout(size_hint_y=None, height=60, spacing=8)
        self.ip = TextInput(text="192.168.0.10", multiline=False, font_size=22)
        self.port = TextInput(text="35000", multiline=False, input_filter="int",
                              font_size=22, size_hint_x=0.4)
        qator.add_widget(self.ip)
        qator.add_widget(self.port)
        ildiz.add_widget(qator)

        self.tugma = Button(text="Tekshirish", font_size=24, size_hint_y=None, height=70)
        self.tugma.bind(on_release=lambda *_: self.boshla())
        ildiz.add_widget(self.tugma)

        skroll = ScrollView()
        self.matn = Label(text="", font_size=20, size_hint_y=None, halign="left", valign="top")
        self.matn.bind(
            width=lambda w, v: setattr(w, "text_size", (v, None)),
            texture_size=lambda w, v: setattr(w, "height", v[1] + 20),
        )
        skroll.add_widget(self.matn)
        ildiz.add_widget(skroll)
        return ildiz

    def on_start(self):
        self.matn.text = ("Telefonni adapterning Wi-Fi tarmog'iga ulang, "
                          "kalitni yoqing va \"Tekshirish\" ni bosing.")

    def boshla(self):
        self.tugma.disabled = True
        self.matn.text = "Tekshirilyapti, biroz kuting..."
        host, port = self.ip.text.strip(), self.port.text.strip() or "35000"
        threading.Thread(target=self.ishchi, args=(host, port), daemon=True).start()

    def ishchi(self, host, port):
        try:
            natija = skaner_qil(host, port)
        except Exception as e:
            natija = f"Kutilmagan xato: {e}"
        Clock.schedule_once(lambda dt: self.tugat(natija))

    def tugat(self, natija):
        self.matn.text = natija
        self.tugma.disabled = False


if __name__ == "__main__":
    NexiaSkaner().run()
