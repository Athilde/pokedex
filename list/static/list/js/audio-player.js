document.querySelectorAll("[data-audio-player]").forEach((player) => {
    const audio = player.querySelector("audio");
    const button = player.querySelector("[data-audio-toggle]");
    const buttonLabel = player.querySelector("[data-audio-label]");
    const buttonIcon = player.querySelector("[data-audio-icon]");
    const message = player.querySelector("[data-audio-message]");

    if (!audio || !button || !buttonLabel || !buttonIcon || !message) {
        return;
    }

    const setPlaybackState = (isPlaying) => {
        player.classList.toggle("is-playing", isPlaying);
        button.setAttribute("aria-pressed", String(isPlaying));
        buttonLabel.textContent = isPlaying ? "Mettre en pause" : "Écouter le cri";
        buttonIcon.textContent = isPlaying ? "Ⅱ" : "▶";
    };

    button.addEventListener("click", async () => {
        message.textContent = "";

        if (audio.paused) {
            try {
                await audio.play();
            } catch {
                setPlaybackState(false);
                message.textContent = "Le cri n’a pas pu être lu. Réessaie plus tard.";
            }
        } else {
            audio.pause();
        }
    });

    audio.addEventListener("play", () => setPlaybackState(true));
    audio.addEventListener("pause", () => setPlaybackState(false));
    audio.addEventListener("ended", () => setPlaybackState(false));
    audio.addEventListener("error", () => {
        setPlaybackState(false);
        message.textContent = "Le cri n’a pas pu être chargé.";
    });
});
