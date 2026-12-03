export const CBERINO_STATES = Object.freeze({
  idle: {
    asset: "/assets/cberino/proud.png",
    announcement: "Cberino está disponível.",
    motion: "",
  },
  thinking: {
    asset: "/assets/cberino/confused.png",
    announcement: "Cberino está pensando.",
    motion: "motion-thinking",
  },
  success: {
    asset: "/assets/cberino/success.png",
    announcement: "Cberino concluiu a resposta.",
    motion: "motion-success",
  },
  confused: {
    asset: "/assets/cberino/confused.png",
    announcement: "Cberino está confuso.",
    motion: "",
  },
  sad: {
    asset: "/assets/cberino/sad.png",
    announcement: "Cberino encontrou um problema.",
    motion: "",
  },
  positive: {
    asset: "/assets/cberino/positive.png",
    announcement: "Cberino faz um gesto positivo.",
    motion: "motion-success",
  },
  negative: {
    asset: "/assets/cberino/negative.png",
    announcement: "Cberino faz um gesto negativo.",
    motion: "",
  },
  surprised: {
    asset: "/assets/cberino/surprised.png",
    announcement: "Cberino está surpreso.",
    motion: "",
  },
  celebrating: {
    asset: "/assets/cberino/celebrating.png",
    announcement: "Cberino está comemorando.",
    motion: "motion-celebrating",
  },
  sleeping: {
    asset: "/assets/cberino/sleeping.png",
    announcement: "Cberino está descansando por inatividade.",
    motion: "",
  },
  goodbye: {
    asset: "/assets/cberino/goodbye.png",
    announcement: "Cberino está se despedindo.",
    motion: "",
  },
  environment: {
    asset: "/assets/cberino/environment.png",
    announcement: "Cberino está cuidando do planeta.",
    motion: "",
  },
  love: {
    asset: "/assets/cberino/love.png",
    announcement: "Cberino demonstra carinho.",
    motion: "",
  },
  proud: {
    asset: "/assets/cberino/proud.png",
    announcement: "Cberino está orgulhoso.",
    motion: "motion-success",
  },
});

const MOTION_CLASSES = [
  "motion-thinking",
  "motion-success",
  "motion-celebrating",
  "motion-idle",
  "motion-confused",
  "motion-environment",
  "motion-love",
];

const ADDITIONAL_MOTIONS = Object.freeze({
  idle: "motion-idle",
  confused: "motion-confused",
  environment: "motion-environment",
  love: "motion-love",
});

export const LAUNCHER_CBERINO_STATES = Object.freeze([
  "proud",
  "love",
  "environment",
  "confused",
]);

export function getNextLauncherCberinoState(currentStateName) {
  const currentIndex = LAUNCHER_CBERINO_STATES.indexOf(currentStateName);
  return LAUNCHER_CBERINO_STATES[(currentIndex + 1) % LAUNCHER_CBERINO_STATES.length];
}

export function getCberinoState(stateName) {
  return CBERINO_STATES[stateName] || CBERINO_STATES.idle;
}

export function createCberinoController(imageElement, announcementElement) {
  let transitionId = 0;
  let currentStateName = "idle";

  function setCberinoState(stateName) {
    const state = getCberinoState(stateName);
    currentStateName = CBERINO_STATES[stateName] ? stateName : "idle";
    transitionId += 1;
    const currentTransition = transitionId;

    imageElement.classList.add("is-changing");
    imageElement.classList.remove(...MOTION_CLASSES);

    window.setTimeout(() => {
      if (currentTransition !== transitionId) return;

      imageElement.src = state.asset;
      announcementElement.textContent = state.announcement;
      imageElement.classList.remove("is-changing");

      const motion = state.motion || ADDITIONAL_MOTIONS[stateName] || "";
      if (motion) {
        imageElement.classList.add(motion);
      }
    }, 120);

    return state;
  }

  return { setCberinoState, getStateName: () => currentStateName };
}

export function preloadCoreCberinoStates() {
  [
    "idle",
    "thinking",
    "success",
    "sad",
    "goodbye",
    "sleeping",
    "love",
    "environment",
    "confused",
  ].forEach((stateName) => {
    const image = new Image();
    image.src = CBERINO_STATES[stateName].asset;
  });
}
