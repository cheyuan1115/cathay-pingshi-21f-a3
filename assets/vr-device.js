(() => {
  const page = document.documentElement;
  const showVrControls = () => { page.dataset.vrDevice = ''; };
  if (/OculusBrowser|\bMeta Quest\b|\bQuest\b/i.test(navigator.userAgent)) {
    showVrControls();
  } else if (navigator.xr?.isSessionSupported) {
    const detectHeadset = () => {
      navigator.xr.isSessionSupported('immersive-vr').then(supported => {
        if (supported) showVrControls();
        else delete page.dataset.vrDevice;
      }).catch(() => { delete page.dataset.vrDevice; });
    };
    detectHeadset();
    navigator.xr.addEventListener?.('devicechange', detectHeadset);
  }
})();
