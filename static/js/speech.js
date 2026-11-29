(function () {
  var root = document.querySelector("[data-speech-root]");
  if (!root) {
    return;
  }
  var blocks = Array.prototype.slice.call(root.querySelectorAll("[data-block]"));
  var status = document.getElementById("reader-status");
  var buttons = {
    start: root.querySelector('[data-speech="start"]'),
    pause: root.querySelector('[data-speech="pause"]'),
    resume: root.querySelector('[data-speech="resume"]'),
    stop: root.querySelector('[data-speech="stop"]'),
    prev: root.querySelector('[data-speech="prev"]'),
    next: root.querySelector('[data-speech="next"]'),
  };
  var rateInput = root.querySelector('[data-speech="rate"]');
  var voiceInput = root.querySelector('[data-speech="voice"]');
  var synth = window.speechSynthesis;
  var index = 0;
  var paused = false;
  var stopped = true;

  function setStatus(message) {
    if (status) {
      status.textContent = message;
    }
  }

  function disableControls(message) {
    Object.keys(buttons).forEach(function (key) {
      if (buttons[key]) {
        buttons[key].disabled = true;
      }
    });
    if (rateInput) {
      rateInput.disabled = true;
    }
    if (voiceInput) {
      voiceInput.disabled = true;
    }
    setStatus(message);
  }

  if (!synth || typeof SpeechSynthesisUtterance === "undefined") {
    disableControls("Bu tarayıcı sesli okumayı desteklemiyor. Metni ekran okuyucu ile okuyabilirsiniz.");
    return;
  }

  function highlight(nextIndex) {
    blocks.forEach(function (block, blockIndex) {
      var active = blockIndex === nextIndex;
      block.classList.toggle("is-current", active);
      if (active) {
        block.setAttribute("aria-current", "true");
      } else {
        block.removeAttribute("aria-current");
      }
    });
  }

  function chosenVoice() {
    var name = voiceInput ? voiceInput.value : "";
    if (!name) {
      return null;
    }
    var voices = synth.getVoices();
    for (var i = 0; i < voices.length; i += 1) {
      if (voices[i].name === name) {
        return voices[i];
      }
    }
    return null;
  }

  function speak(nextIndex, moveFocus) {
    if (!blocks.length) {
      setStatus("Okunacak metin yok.");
      return;
    }
    index = Math.max(0, Math.min(nextIndex, blocks.length - 1));
    stopped = false;
    paused = false;
    synth.cancel();
    highlight(index);
    var utterance = new SpeechSynthesisUtterance(blocks[index].textContent || "");
    utterance.rate = rateInput ? Number(rateInput.value) : 1;
    utterance.lang = root.getAttribute("data-lang") || "tr-TR";
    var voice = chosenVoice();
    if (voice) {
      utterance.voice = voice;
    }
    utterance.onend = function () {
      if (stopped || paused) {
        return;
      }
      if (index < blocks.length - 1) {
        speak(index + 1, false);
      } else {
        setStatus("Okuma tamamlandı.");
        stopped = true;
      }
    };
    setStatus("Paragraf " + (index + 1) + " okunuyor.");
    synth.speak(utterance);
    if (moveFocus) {
      blocks[index].focus();
    }
  }

  function loadVoices() {
    if (!voiceInput) {
      return;
    }
    var voices = synth.getVoices();
    var stored = window.localStorage ? localStorage.getItem("erisses.voice") : "";
    var preferred = (root.getAttribute("data-lang") || "").slice(0, 2);
    voiceInput.innerHTML = "";
    var empty = document.createElement("option");
    empty.value = "";
    empty.textContent = voices.length ? "Varsayılan ses" : "Ses bulunamadı";
    voiceInput.appendChild(empty);
    voices.forEach(function (voice) {
      var option = document.createElement("option");
      option.value = voice.name;
      option.textContent = voice.name + " (" + voice.lang + ")";
      if (stored && stored === voice.name) {
        option.selected = true;
      }
      voiceInput.appendChild(option);
    });
    if (!stored) {
      var match = voices.filter(function (voice) {
        return voice.lang && voice.lang.toLowerCase().indexOf(preferred) === 0;
      })[0];
      if (match) {
        voiceInput.value = match.name;
      }
    }
    if (!voices.length) {
      setStatus("Bu tarayıcıda ses listesi boş. Metin ekranda kalır.");
    }
  }

  if (synth.addEventListener) {
    synth.addEventListener("voiceschanged", loadVoices);
  } else if (synth.onvoiceschanged !== undefined) {
    synth.onvoiceschanged = loadVoices;
  }
  loadVoices();

  buttons.start.addEventListener("click", function () { speak(index || 0, false); });
  buttons.pause.addEventListener("click", function () {
    paused = true;
    if (typeof synth.pause === "function") {
      synth.pause();
    } else {
      synth.cancel();
    }
    setStatus("Okuma duraklatıldı.");
  });
  buttons.resume.addEventListener("click", function () {
    if (paused && typeof synth.resume === "function" && synth.paused) {
      paused = false;
      synth.resume();
      setStatus("Okuma devam ediyor.");
      return;
    }
    speak(index, false);
  });
  buttons.stop.addEventListener("click", function () {
    stopped = true;
    paused = false;
    synth.cancel();
    highlight(-1);
    setStatus("Okuma durduruldu.");
  });
  buttons.prev.addEventListener("click", function () { speak(index - 1, true); });
  buttons.next.addEventListener("click", function () { speak(index + 1, true); });
  if (voiceInput) {
    voiceInput.addEventListener("change", function () {
      if (window.localStorage) {
        localStorage.setItem("erisses.voice", voiceInput.value);
      }
    });
  }
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
      stopped = true;
      paused = false;
      synth.cancel();
      highlight(-1);
      setStatus("Okuma durduruldu.");
    }
  });
})();
