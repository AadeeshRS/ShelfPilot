import "react-native-url-polyfill/auto";
import { ApiError, boxPercent, read, reason, type Client, type Wire } from "@shelfpilot/client";
import { authenticatedClient, useSession } from "@shelfpilot/client/session";
import { createClient } from "@supabase/supabase-js";
import { CameraView, useCameraPermissions } from "expo-camera";
import { File } from "expo-file-system";
import * as SecureStore from "expo-secure-store";
import { useEffect, useRef, useState, type ReactNode } from "react";
import {
  AccessibilityInfo, Animated, AppState, BackHandler, Image, Linking, Pressable, ScrollView, StatusBar, StyleSheet, Text,
  TextInput, useWindowDimensions, View,
} from "react-native";
import { SafeAreaProvider, SafeAreaView } from "react-native-safe-area-context";
import { clearPhoto, photoKey, PhotoError, preparePhoto, rememberPhoto, removePhoto, restorePhoto, uploadPhoto, type PendingPhoto } from "./scan-upload";

const provider = process.env.EXPO_PUBLIC_SUPABASE_URL;
const publishableKey = process.env.EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY;
const supabase = provider && publishableKey ? createClient(provider, publishableKey, {
  auth: {
    storage: {
      getItem: (key) => SecureStore.getItemAsync(key),
      setItem: (key, value) => SecureStore.setItemAsync(key, value),
      removeItem: (key) => SecureStore.deleteItemAsync(key),
    },
    autoRefreshToken: true, persistSession: true, detectSessionInUrl: false,
  },
}) : null;
const api = supabase ? authenticatedClient(
  process.env.EXPO_PUBLIC_API_URL ?? "http://127.0.0.1:8000", supabase.auth,
) : null;

type Tab = "Scan" | "History" | "Tasks";
type Screen = "shelves" | "photos" | "camera" | "preview" | "result";
const tabs: Tab[] = ["Scan", "History", "Tasks"];
const label = (value: string) => value.toLowerCase().replaceAll("_", " ");
const qualityLabel = (value: string) => value === "OK" ? "Coverage complete" :
  value === "INCONCLUSIVE" ? "Inconclusive" : label(value);
const failure = (error: unknown) => error instanceof Error ? error.message : "Something went wrong. Try again.";

function Action({ text, press, secondary, disabled, selected, compact, quiet }: {
  text: string; press: () => void; secondary?: boolean; disabled?: boolean; selected?: boolean; compact?: boolean; quiet?: boolean;
}) {
  return <Pressable accessibilityRole={selected === undefined ? "button" : "tab"} accessibilityState={{ disabled, selected }} disabled={disabled}
    onPress={press} style={({ pressed }) => [s.button, secondary && s.secondary,
      compact && s.compact, quiet && s.quiet, selected !== undefined && s.destination, selected && s.selected, pressed && s.pressed, disabled && s.disabled]}>
    <Text style={[s.buttonText, secondary && s.secondaryText, quiet && s.quietText]}>{text}</Text>
  </Pressable>;
}

function Message({ children, error = false }: { children: ReactNode; error?: boolean }) {
  return <Text accessibilityLiveRegion={error ? "assertive" : "polite"} style={[s.notice, error && s.error]}>
    {children}
  </Text>;
}

function Login({ configured }: { configured: boolean }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function signIn() {
    if (!supabase) return;
    setError("");
    setBusy(true);
    try {
      const result = await supabase.auth.signInWithPassword({ email: email.trim(), password });
      if (result.error) setError("Sign-in failed. Check your demo account details.");
    } catch {
      setError("Could not reach the sign-in service. Try again.");
    } finally { setBusy(false); }
  }
  return <ScrollView contentContainerStyle={s.login} keyboardShouldPersistTaps="handled">
    <Text style={s.brandLarge}>ShelfPilot</Text>
    <Text accessibilityRole="header" style={s.title}>Associate sign-in</Text>
    <Text style={s.muted}>Scan shelves and see work assigned to you.</Text>
    {!configured && <Message error>Configure the development sign-in service.</Message>}
    <Text style={s.caption}>Email</Text>
    <TextInput accessibilityLabel="Email" style={s.input} autoCapitalize="none" autoComplete="email"
      keyboardType="email-address" value={email} onChangeText={setEmail} />
    <Text style={s.caption}>Password</Text>
    <TextInput accessibilityLabel="Password" style={s.input} secureTextEntry autoComplete="password"
      value={password} onChangeText={setPassword} onSubmitEditing={() => void signIn()} />
    {error ? <Message error>{error}</Message> : null}
    <Action text={busy ? "Signing in…" : "Sign in"} press={() => void signIn()}
      disabled={busy || !configured || !email || !password} />
  </ScrollView>;
}

export default function App() {
  const session = useSession(supabase);
  useEffect(() => {
    if (!supabase) return;
    const auth = supabase.auth;
    if (AppState.currentState === "active") void auth.startAutoRefresh();
    const subscription = AppState.addEventListener("change", (state) => {
      if (state === "active") void auth.startAutoRefresh();
      else void auth.stopAutoRefresh();
    });
    return () => { subscription.remove(); void auth.stopAutoRefresh(); };
  }, []);
  return <SafeAreaProvider><SafeAreaView style={s.safe} edges={["top", "bottom", "left", "right"]}>
    <StatusBar barStyle="dark-content" />
    {!api ? <Login configured={false} /> : session === undefined ? <Message>Checking your session…</Message> :
      session ? <Account key={session.user.id} client={api} /> : <Login configured />}
  </SafeAreaView></SafeAreaProvider>;
}

function Account({ client }: { client: Client }) {
  const [profile, setProfile] = useState<Wire["CurrentUser"]>();
  const [stores, setStores] = useState<Wire["Store"][]>([]);
  const [store, select] = useState<Wire["Store"]>();
  const [error, setError] = useState("");
  const [version, reload] = useState(0);
  useEffect(() => {
    let active = true;
    Promise.all([read(client.GET("/v1/me")), read(client.GET("/v1/stores"))]).then(
      ([me, list]) => { if (active) { setProfile(me); setStores(list.items); } },
      (problem) => { if (active) setError(failure(problem)); },
    );
    return () => { active = false; };
  }, [client, version]);
  if (store && profile) return <Work key={store.id} client={client} store={store}
    user={profile.user_id} changeStore={() => select(undefined)} />;
  return <><View style={s.top}><Text style={s.brand}>ShelfPilot</Text>
    <Action text="Sign out" secondary press={() => void supabase?.auth.signOut({ scope: "local" })} /></View>
    <ScrollView contentContainerStyle={s.content}>
      <Text accessibilityRole="header" style={s.title}>Choose a store</Text>
      {error ? <><Message error>{error}</Message><Action text="Retry" press={() => {
        setError(""); reload((value) => value + 1);
      }} /></> : !profile ? <Message>Loading your stores…</Message> :
        <><Text style={s.muted}>{profile.display_name}</Text>
          {!stores.length && <Message>No active stores are assigned to this account.</Message>}
          {stores.map((item) => <Action key={item.id} text={item.name} press={() => select(item)} />)}
        </>}
    </ScrollView></>;
}

function Work({ client, store, user, changeStore }: {
  client: Client; store: Wire["Store"]; user: string; changeStore: () => void;
}) {
  const [tab, setTab] = useState<Tab>("Scan");
  const [screen, setScreen] = useState<Screen>("shelves");
  const [shelves, setShelves] = useState<Wire["Shelf"][]>();
  const [catalog, setCatalog] = useState<Wire["Product"][]>([]);
  const [shelf, setShelf] = useState<Wire["Shelf"]>();
  const [plan, setPlan] = useState<Wire["Planogram"]>();
  const [history, setHistory] = useState<Wire["Scan"][]>();
  const [tasks, setTasks] = useState<Wire["Task"][]>();
  const [scan, setScan] = useState<Wire["Scan"]>();
  const [pending, setPending] = useState<PendingPhoto>();
  const [draftReady, setDraftReady] = useState(false);
  const [draftError, setDraftError] = useState("");
  const [photoError, setPhotoError] = useState("");
  const [cameraError, setCameraError] = useState("");
  const [uploadError, setUploadError] = useState("");
  const [previewFailed, setPreviewFailed] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState("");
  const [percent, setPercent] = useState<number>();
  const [pausable, setPausable] = useState(false);
  const [completed, setCompleted] = useState("");
  const [taskError, setTaskError] = useState<{ id: string; text: string }>();
  const [reload, setReload] = useState(0);
  const [permission, requestPermission] = useCameraPermissions();
  const [cameraReady, setCameraReady] = useState(false);
  const camera = useRef<CameraView>(null);
  const cancelUpload = useRef<(() => Promise<void>) | null>(null);
  const planRequest = useRef(0);
  const { width } = useWindowDimensions();
  const path = { store_id: store.id };
  const savedKey = photoKey(user, store.id);
  const productName = (id: string | null) => id ? catalog.find((p) => p.id === id)?.name ?? "Catalog item" : "Unknown product";
  const shelfName = (id: string) => shelves?.find((item) => item.id === id)?.code ?? "Shelf";
  const refresh = () => { setError(""); setReload((value) => value + 1); };

  useEffect(() => {
    let active = true;
    const scoped = { store_id: store.id };
    Promise.all([
      read(client.GET("/v1/stores/{store_id}/shelves", { params: { path: scoped } })),
      read(client.GET("/v1/stores/{store_id}/catalog", { params: { path: scoped } })),
    ]).then(([shelfData, products]) => {
      if (!active) return;
      setShelves(shelfData.items); setCatalog(products.items);
    }, (problem) => { if (active) setError(failure(problem)); });
    return () => { active = false; };
  }, [client, store.id]);

  useEffect(() => {
    let active = true;
    restorePhoto(savedKey).then((restored) => {
      if (active && restored) {
        setPending(restored);
        setPreviewFailed(!new File(restored.uri).exists);
        setScreen("preview");
      }
      if (active) setDraftReady(true);
    }).catch((problem) => {
      if (!active) return;
      if (problem instanceof PhotoError) {
        setDraftError(problem.message);
        setDraftReady(true);
      } else {
        setDraftError("Could not check for a saved photo. Reopen this store to try again.");
      }
    });
    return () => { active = false; };
  }, [savedKey]);

  useEffect(() => {
    let active = true;
    const scoped = { store_id: store.id };
    if (tab === "History") {
      read(client.GET("/v1/stores/{store_id}/scans", { params: { path: scoped } })).then(
        (data) => { if (active) setHistory(data.items); },
        (problem) => { if (active) setError(failure(problem)); },
      );
    }
    if (tab === "Tasks") {
      read(client.GET("/v1/stores/{store_id}/tasks", { params: { path: scoped } })).then(
        (data) => { if (active) setTasks(data.items); },
        (problem) => { if (active) setError(failure(problem)); },
      );
    }
    return () => { active = false; };
  }, [client, store.id, tab, reload]);

  const scanId = scan?.id;
  const ongoing = scan && !["ANALYZED", "FAILED", "CREATED"].includes(scan.status);
  useEffect(() => {
    if (!scanId || !ongoing) return;
    let active = true;
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const next = await read(client.GET("/v1/stores/{store_id}/scans/{scan_id}", {
          params: { path: { store_id: store.id, scan_id: scanId! } },
        }));
        if (!active) return;
        setScan(next); setError("");
      } catch (problem) {
        if (active) setError(failure(problem));
      }
      if (active) timer = setTimeout(() => void poll(), 1800);
    }
    void poll();
    return () => { active = false; clearTimeout(timer); };
  }, [client, store.id, scanId, ongoing]);

  function back() {
    if (busy) {
      if (screen === "preview" && cancelUpload.current) void pause();
      return true;
    }
    if (screen === "result") { setScreen("shelves"); setScan(undefined); return true; }
    if (tab !== "Scan") { setTab("Scan"); return true; }
    if (screen === "preview" || screen === "camera") { setScreen(shelf ? "photos" : "shelves"); return true; }
    if (screen === "photos") { planRequest.current++; setError(""); setScreen("shelves"); return true; }
    return false;
  }
  useEffect(() => {
    const handler = BackHandler.addEventListener("hardwareBackPress", back);
    return () => handler.remove();
  });

  async function selectShelf(item: Wire["Shelf"]) {
    if (!draftReady) return;
    const request = ++planRequest.current;
    setShelf(item); setPlan(undefined); setError(""); setPhotoError(""); setCameraError(""); setScreen("photos");
    try {
      const next = await read(client.GET("/v1/stores/{store_id}/shelves/{shelf_id}/planogram", {
      params: { path: { ...path, shelf_id: item.id } },
      }));
      if (request === planRequest.current) setPlan(next);
    } catch {
      if (request === planRequest.current) setError("Could not load the planogram. Back to shelves to retry.");
    }
  }

  async function stage(file: File, recovery = false) {
    const shelfId = recovery ? pending?.shelf : shelf?.id;
    if (!shelfId) return;
    if (pending?.scanId && !recovery) throw new PhotoError("Resume the current upload before taking another photo.");
    let next = await preparePhoto(file, shelfId);
    if (recovery && pending?.scanId) {
      if (next.digest !== pending.digest || next.size !== pending.size) {
        removePhoto(next.uri);
        throw new PhotoError("This JPEG differs from the saved photo. Choose the original to resume.");
      }
      next = { ...pending, uri: next.uri };
    }
    await rememberPhoto(savedKey, next, pending?.uri ?? "");
    setDraftError(""); setPreviewFailed(false); setUploadError("");
    setPending(next); setScreen("preview");
  }
  async function chooseFile(recovery = false) {
    const showError = recovery ? setUploadError : setPhotoError;
    setBusy(true); showError("");
    try {
      const chosen = await File.pickFileAsync({ mimeTypes: ["image/jpeg"] });
      if (!chosen.canceled) await stage(chosen.result, recovery);
    } catch (problem) {
      if (!(problem instanceof PhotoError)) console.warn("Photo import could not be staged.");
      showError(problem instanceof PhotoError ? problem.message : "Couldn’t open this photo. Choose another JPEG or check available storage.");
    }
    finally { setBusy(false); }
  }
  async function openCamera() {
    setCameraError(""); setBusy(true);
    try {
      const grant = permission?.granted ? permission : await requestPermission();
      if (!grant.granted) {
        setCameraError(grant.canAskAgain ? "Camera access was denied. Tap Open camera to try again, or choose a fixture JPEG." :
          "Camera access is off. Open Android settings to allow it, or choose a fixture JPEG.");
        return;
      }
      setCameraReady(false); setScreen("camera");
    } catch {
      setCameraError("Could not request camera access. Try again or choose a fixture JPEG.");
    } finally { setBusy(false); }
  }
  async function takePhoto() {
    setBusy(true); setCameraError("");
    try {
      const photo = await camera.current?.takePictureAsync({ quality: .8 });
      if (!photo) throw new Error("Camera did not return a photo. Try again.");
      await stage(new File(photo.uri));
    } catch (problem) {
      setCameraError(problem instanceof PhotoError ? problem.message : "Could not save the camera photo. Try again or check available storage.");
    }
    finally { setBusy(false); }
  }
  async function pause() {
    setPausable(false);
    try { await cancelUpload.current?.(); }
    catch { setUploadError("Could not pause the transfer. Wait for the upload to finish."); }
  }
  async function submit() {
    if (!pending) return;
    setBusy(true); setUploadError(""); setPercent(undefined); setProgress("Preparing upload…");
    try {
      const next = await uploadPhoto(client, store.id, pending, async (value) => {
        setPending(value);
        await rememberPhoto(savedKey, value);
      }, (sent, total) => {
        setPercent(total > 0 && sent < total ? Math.max(0, Math.floor(sent / total * 100)) : undefined);
        setProgress(total > 0 && sent >= total ? "Verifying photo…" : "Uploading photo…");
      }, (cancel) => {
        cancelUpload.current = cancel; setPausable(Boolean(cancel));
        setPercent(undefined); setProgress(cancel ? "Uploading photo…" : "Verifying photo…");
      });
      await clearPhoto(savedKey, pending);
      setPending(undefined); setScan(next); setScreen("result");
    } catch (problem) {
      setUploadError(problem instanceof PhotoError ? problem.message : "Could not finish the upload. Check your connection and retry.");
    } finally { setBusy(false); setProgress(""); }
  }
  async function progressTask(task: Wire["Task"]) {
    setBusy(true); setTaskError(undefined);
    try {
      const changed = await read(client.PATCH("/v1/stores/{store_id}/tasks/{task_id}", {
        params: { path: { ...path, task_id: task.id }, header: { "If-Match": `"${task.version}"` } },
        body: { status: task.status === "OPEN" ? "IN_PROGRESS" : "DONE" },
      }));
      setTasks((items) => items?.map((item) => item.id === changed.id ? changed : item));
      if (changed.status === "DONE") {
        setCompleted(changed.id);
        AccessibilityInfo.announceForAccessibility("Task completed");
      }
    } catch (problem) {
      setTaskError({ id: task.id, text: problem instanceof ApiError && problem.status === 409 ?
        "This task changed. Review the updated task and try again." : "Could not update the task. Try again." });
      setReload((value) => value + 1);
    } finally { setBusy(false); }
  }
  function navigate(target: Tab) {
    if (target === tab) return;
    planRequest.current++;
    setCompleted("");
    setError(""); setTab(target); setScan(undefined); setScreen(target === "Scan" && pending ? "preview" : "shelves");
  }

  const shelfFlow = tab === "Scan" && ["photos", "camera", "preview"].includes(screen);
  const contextShelf = screen === "preview" && pending ? shelfName(pending.shelf) : shelf?.code;
  return <View style={[s.flex, width >= 720 && s.expanded]}>
    <View style={s.top}>
      {shelfFlow && <Action text="Back" quiet disabled={busy && !pausable} press={back} />}
      <View style={s.flex}><Text style={s.brand}>{store.name}</Text>
        {shelfFlow && contextShelf && <Text style={s.storeName}>{contextShelf}</Text>}
      </View>
      <Action text="Change store" quiet disabled={busy} press={changeStore} /></View>
    <ScrollView style={s.flex} contentContainerStyle={s.content} keyboardShouldPersistTaps="handled">
      {error ? <Message error>{error}</Message> : null}
      {screen === "result" && scan ? <>
        <Action text={tab === "History" ? "Back to history" : "Back to shelves"} secondary compact press={back} />
        <EvidenceView key={scan.id} client={client} scan={scan} productName={productName} />
      </> : tab === "Scan" ? <>
        {screen === "shelves" && <>
          <Text accessibilityRole="header" style={s.title}>Scan a shelf</Text>
          {draftError ? <Message error>{draftError}</Message> : null}
          {!draftReady && <Text style={s.muted}>Checking for a saved photo…</Text>}
          {pending && <Action text="Resume upload" press={() => setScreen("preview")} />}
          {!shelves && <Message>{error ? "Switch stores to retry shelf loading." : "Loading shelves…"}</Message>}
          {shelves?.length === 0 && <Message>No shelves are configured for this store.</Message>}
          {shelves?.map((item) => <Pressable key={item.id} accessibilityRole="button"
            disabled={!draftReady || Boolean(pending?.scanId)}
            accessibilityState={{ disabled: !draftReady || Boolean(pending?.scanId) }}
            accessibilityLabel={`Shelf ${item.code}, ${item.zone}`} onPress={() => void selectShelf(item)}
            style={s.listItem}><Text style={s.subheading}>{item.code}</Text><Text style={s.muted}>{item.zone}</Text></Pressable>)}
        </>}
        {screen === "photos" && <>
          <View style={s.shelfSection}>
            <Text accessibilityRole="header" style={s.title}>Shelf {shelf?.code}</Text>
            {plan && <Text style={s.muted}>{shelf?.zone} · {plan.slots.length} planogram slots</Text>}
            <Text style={s.body}>Fit the entire shelf in the frame, including both ends.</Text>
            <Action text="Open camera" disabled={busy} press={() => void openCamera()} />
            {cameraError ? <Message error>{cameraError}</Message> : null}
            {permission && !permission.granted && !permission.canAskAgain &&
              <Action text="Open Android settings" secondary press={() => void Linking.openSettings().catch(() =>
                setCameraError("Open Settings on your phone to allow camera access."))} />}
            <Action text="Choose fixture JPEG" secondary disabled={busy} press={() => void chooseFile()} />
            {photoError ? <Message error>{photoError}</Message> : null}
          </View>
        </>}
        {screen === "camera" && <>
          <Text accessibilityRole="header" style={s.title}>Frame shelf {shelf?.code}</Text>
          <View style={s.camera}>
            <CameraView ref={camera} style={StyleSheet.absoluteFill} facing="back" onCameraReady={() => setCameraReady(true)}
              onMountError={() => {
                setCameraReady(false); setCameraError("Could not open the camera. Go back to try again or choose a JPEG.");
              }} />
            <View pointerEvents="none" style={s.frame} />
          </View>
          {cameraError ? <Message error>{cameraError}</Message> : null}
          <Action text={busy ? "Capturing…" : "Capture photo"} disabled={!cameraReady || busy} press={() => void takePhoto()} />
        </>}
        {screen === "preview" && pending && <>
          <Text accessibilityRole="header" style={s.title}>Review photo</Text>
          {previewFailed ? <Message error>Couldn’t open the saved preview. {pending.scanId ?
            "Choose the original JPEG to resume, or retry if the transfer already reached the server." : "Choose another JPEG."}</Message> :
            <Image key={pending.uri} source={{ uri: pending.uri }} accessibilityLabel={`Preview for shelf ${shelfName(pending.shelf)}`}
              style={s.preview} resizeMode="contain" onError={() => setPreviewFailed(true)} />}
          <Text style={s.muted}>Shelf {shelfName(pending.shelf)} · JPEG · {Math.ceil(pending.size / 1024)} KB</Text>
          {progress ? <View style={s.transfer} accessibilityRole="progressbar" accessibilityLabel={progress}
            accessibilityValue={percent === undefined ? { text: progress } : { min: 0, max: 100, now: percent }}>
            <Text style={s.transferText} accessibilityLiveRegion="polite">{progress}</Text>
            {percent !== undefined && <Text style={s.transferText} importantForAccessibility="no">{percent}%</Text>}
            {percent !== undefined && <View style={[s.meter, { width: `${percent}%` }]} />}
          </View> : <Action text={pending.scanId || uploadError ? "Retry upload" : "Upload photo"}
            disabled={busy || (previewFailed && !pending.scanId)} press={() => void submit()} />}
          {pausable && <Action text="Pause upload" secondary press={() => void pause()} />}
          {uploadError ? <Message error>{uploadError}</Message> : null}
          {!busy && (previewFailed ?
            <Action text={pending.scanId ? "Choose original JPEG" : "Choose another JPEG"} secondary press={() => void chooseFile(true)} /> :
            !pending.scanId && <Action text="Retake or choose another" secondary press={() => {
              const current = shelves?.find((item) => item.id === pending.shelf);
              if (current) void selectShelf(current);
              else setScreen("shelves");
            }} />)}
        </>}
      </> : tab === "History" ? <>
        <Text accessibilityRole="header" style={s.title}>Scan history</Text>
        <Action text="Refresh scans" secondary compact press={refresh} />
        {!history && !error && <Message>Loading scans…</Message>}
        {history?.length === 0 && <Message>No scans yet. Capture a shelf to get started.</Message>}
        {history?.map((item) => <Pressable key={item.id} accessibilityRole="button" style={s.listItem}
          accessibilityLabel={`Open ${shelfName(item.shelf_id)} scan ${item.id}`}
          onPress={() => { setScan(item); setScreen("result"); }}>
          <Text style={s.subheading}>{shelfName(item.shelf_id)} · {qualityLabel(item.quality_status ?? item.status)}</Text>
          <Text style={s.muted}>{new Date(item.created_at).toLocaleString()} · {item.anomaly_count} issues</Text>
        </Pressable>)}
      </> : <>
        <Text accessibilityRole="header" style={s.title}>My tasks</Text>
        <Action text="Refresh tasks" secondary compact press={refresh} />
        {!tasks && !error && <Message>Loading assigned work…</Message>}
        {tasks?.length === 0 && <Message>There is no work assigned to you.</Message>}
        {tasks?.map((task) => <View key={task.id} style={s.card}>
          <View style={s.inline}>
            <Text style={s.shelfCode}>{shelfName(task.shelf_id)}</Text>
            <Text style={s.subheading}>{productName(task.product_id)}</Text>
            {task.id === completed && task.status === "DONE" && <CompletionMark />}
            <Text style={task.status === "DONE" ? s.done : s.muted}>{task.quantity} facings · {task.status === "DONE" ? "Completed" : label(task.status)}</Text>
          </View>
          {["OPEN", "IN_PROGRESS"].includes(task.status) &&
            <Action text={task.status === "OPEN" ? "Start task" : "Complete task"} disabled={busy}
              press={() => void progressTask(task)} />}
          {taskError?.id === task.id && <Message error>{taskError.text}</Message>}
        </View>)}
      </>}
    </ScrollView>
    <View style={s.nav} accessibilityRole="tablist">{tabs.map((item) => <View key={item} style={s.tab}>
      <Action text={item} secondary selected={tab === item} disabled={busy || !draftReady} press={() => navigate(item)} />
    </View>)}</View>
  </View>;
}

function CompletionMark() {
  const reveal = useRef(new Animated.Value(0)).current;
  useEffect(() => {
    const show = (reduced: boolean) => {
      if (reduced) reveal.setValue(18);
      else Animated.timing(reveal, { toValue: 18, duration: 160, useNativeDriver: false }).start();
    };
    let active = true;
    void AccessibilityInfo.isReduceMotionEnabled().then((reduced) => { if (active) show(reduced); },
      () => { if (active) show(true); });
    const listener = AccessibilityInfo.addEventListener("reduceMotionChanged", show);
    return () => { active = false; listener.remove(); reveal.stopAnimation(); };
  }, [reveal]);
  return <View style={s.checkSpace} importantForAccessibility="no-hide-descendants">
    <Animated.View style={{ width: reveal, height: 16, overflow: "hidden" }}><View style={s.check} /></Animated.View>
  </View>;
}

function EvidenceView({ client, scan, productName }: {
  client: Client; scan: Wire["Scan"]; productName: (id: string | null) => string;
}) {
  const [details, setDetails] = useState<{ detections: Wire["Detection"][]; anomalies: Wire["Anomaly"][] }>();
  const [image, setImage] = useState<Wire["ImageAccess"]>();
  const [imageError, setImageError] = useState(false);
  const [imageRetry, setImageRetry] = useState(0);
  const [overlay, setOverlay] = useState(true);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const meta = scan.evidence_metadata;
  useEffect(() => {
    if (scan.status !== "ANALYZED") return;
    let active = true;
    const path = { store_id: scan.store_id, scan_id: scan.id };
    read(client.GET("/v1/stores/{store_id}/scans/{scan_id}/image-access", { params: { path } })).then(
      (photo) => { if (active) setImage(photo); },
      () => { if (active) setImageError(true); },
    );
    return () => { active = false; };
  }, [client, scan.id, scan.store_id, scan.status, imageRetry]);
  useEffect(() => {
    if (scan.status !== "ANALYZED") return;
    let active = true;
    const path = { store_id: scan.store_id, scan_id: scan.id };
    Promise.all([
      read(client.GET("/v1/stores/{store_id}/scans/{scan_id}/detections", { params: { path } })),
      read(client.GET("/v1/stores/{store_id}/anomalies", {
        params: { path: { store_id: scan.store_id }, query: { scan_id: scan.id } },
      })),
    ]).then(([detections, anomalies]) => {
      if (active) setDetails({ detections: detections.items, anomalies: anomalies.items });
    }, () => { if (active) setError("Could not load the findings. Refresh evidence to try again."); });
    return () => { active = false; };
  }, [client, scan.id, scan.store_id, scan.status, retry]);
  const message = reason(scan);
  return <>
    <Text accessibilityRole="header" style={s.title}>Scan result</Text>
    <Text style={s.subheading} accessibilityLiveRegion="polite">{qualityLabel(scan.quality_status ?? scan.status)}</Text>
    {message ? <Message>{message}{meta?.quality_reason_codes.includes("UNSUPPORTED_FIXTURE") &&
      " Choose a supplied fixture JPEG to see a fixture result."}</Message> : null}
    {!meta && !message && <Message>{scan.status === "CREATED" ?
      "Upload is awaiting a photo. Resume it from the Scan tab." : "Processing your shelf photo…"}</Message>}
    {meta && <>
      {imageError ? <><Message error>Couldn’t open the private photo. Retry to request access again.</Message>
        <Action text="Retry photo" secondary press={() => {
          setImage(undefined); setImageError(false); setImageRetry((value) => value + 1);
        }} /></> : <View style={[s.evidence, { aspectRatio: meta.oriented_image_width / meta.oriented_image_height }]}>
        {image ? <>
          <Image source={{ uri: image.url }} accessibilityLabel={details ?
            `Shelf photo with ${details.detections.length} visible detections` : "Shelf photo"}
            resizeMode="stretch" style={s.orientedPhoto} onError={() => setImageError(true)} />
          {overlay && details?.detections.map((item, index) =>
            <View importantForAccessibility="no-hide-descendants" key={item.id} style={[s.box, boxPercent(item.bbox_normalized)]}>
              <Text style={s.boxIndex}>{index + 1}</Text>
            </View>)}
        </> : <Message>Opening private photo…</Message>}
      </View>}
      <View style={s.inline}>
        <Text style={s.provenance}>{scan.inference_source === "fixture" ?
          `Fixture evidence · ${scan.model_version}` : "Phase 1 fixture demo"}</Text>
        {Boolean(details?.detections.length) && image && !imageError &&
          <Action text={overlay ? "Hide boxes" : "Show boxes"} secondary compact press={() => setOverlay((value) => !value)} />}
      </View>
    </>}
    {error ? <><Message error>{error}</Message>
      <Action text="Refresh evidence" secondary press={() => { setError(""); setRetry((value) => value + 1); }} /></> :
      meta && !details ? <Message>Loading findings…</Message> : null}
    {details && meta && <>
      {details.anomalies.map((item) => {
        const slot = meta.planogram_snapshot.slots.find((entry) => entry.id === item.planogram_slot_id);
        return <Message key={item.id}>{slot ? `Slot ${String.fromCharCode(65 + slot.col_no)} · ` : ""}
          Missing-facing candidate. {item.observed_facings} visible / {item.expected_facings} expected.</Message>;
      })}
      {!details.anomalies.length && <Text style={s.muted}>No discrepancy candidates.</Text>}
      {details.anomalies.length > 0 && <Text style={s.muted}>Counts describe visible shelf facings.</Text>}
      <Text style={s.subheading}>Detections</Text>
      {details.detections.map((item, index) => <Text key={item.id} style={s.body}>
        {index + 1}. {productName(item.sku_id)} · {label(item.confidence_band)}
      </Text>)}
      {!details.detections.length && <Text style={s.muted}>No detections.</Text>}
    </>}
  </>;
}

const s = StyleSheet.create({
  flex: { flex: 1 },
  safe: { flex: 1, backgroundColor: "#f3f2ee" },
  expanded: { alignSelf: "center", width: "100%", maxWidth: 740 },
  top: { paddingHorizontal: 16, paddingVertical: 8, backgroundColor: "#272c32",
    flexDirection: "row", justifyContent: "space-between", alignItems: "center", gap: 12 },
  content: { padding: 16, gap: 10, paddingBottom: 32 },
  shelfSection: { paddingTop: 12, gap: 12, borderTopWidth: 1, borderColor: "#d5d5cf" },
  login: { flexGrow: 1, justifyContent: "center", padding: 24, gap: 12 },
  brand: { color: "#fcfcf9", fontSize: 21, fontWeight: "800", letterSpacing: -0.5 },
  brandLarge: { color: "#2b4862", fontSize: 25, fontWeight: "800", marginBottom: 15 },
  title: { color: "#252a2e", fontSize: 26, fontWeight: "700", letterSpacing: -0.7 },
  subheading: { color: "#252a2e", fontSize: 18, fontWeight: "700" },
  storeName: { color: "#edf0f3", fontSize: 14 },
  inline: { flexDirection: "row", alignItems: "center", flexWrap: "wrap", columnGap: 8, rowGap: 8 },
  shelfCode: { color: "#272c32", backgroundColor: "#eaeae5", paddingHorizontal: 6, fontWeight: "700" },
  caption: { color: "#252a2e", fontSize: 14, fontWeight: "700" },
  muted: { color: "#545a60", fontSize: 15, lineHeight: 22 },
  body: { color: "#252a2e", fontSize: 15, lineHeight: 21 },
  input: { color: "#252a2e", backgroundColor: "#fcfcf9", minHeight: 52, paddingHorizontal: 15,
    borderWidth: 1, borderColor: "#7e8791", borderRadius: 12, fontSize: 16 },
  button: { backgroundColor: "#2b4862", borderColor: "#2b4862", borderWidth: 1, minHeight: 48, minWidth: 48,
    justifyContent: "center", alignItems: "center", paddingVertical: 10, paddingHorizontal: 12, borderRadius: 5 },
  secondary: { backgroundColor: "#fcfcf9", borderColor: "#a9adb0" },
  compact: { alignSelf: "flex-start", backgroundColor: "transparent", borderColor: "transparent" },
  quiet: { backgroundColor: "transparent", borderColor: "transparent", flexShrink: 1, maxWidth: "48%" },
  quietText: { color: "#edf0f3" },
  destination: { backgroundColor: "transparent", borderColor: "transparent", paddingHorizontal: 4 },
  selected: { backgroundColor: "#e3e8ed", borderBottomColor: "#2b4862", borderBottomWidth: 3 },
  buttonText: { color: "#ffffff", fontSize: 14, textAlign: "center", fontWeight: "700" },
  secondaryText: { color: "#272c32" },
  pressed: { opacity: 0.8 },
  disabled: { opacity: 0.55 },
  transfer: { minHeight: 48, padding: 12, gap: 8, justifyContent: "space-between", flexDirection: "row",
    flexWrap: "wrap", alignItems: "center", overflow: "hidden", borderRadius: 5, backgroundColor: "#dfe7ee" },
  transferText: { color: "#213e59", fontWeight: "700", fontVariant: ["tabular-nums"] },
  meter: { position: "absolute", bottom: 0, left: 0, height: 3, backgroundColor: "#2b4862" },
  done: { color: "#20513b", fontWeight: "700" },
  checkSpace: { width: 18, height: 16 },
  check: { marginLeft: 4, width: 8, height: 13, borderRightWidth: 2, borderBottomWidth: 2,
    borderColor: "#20513b", transform: [{ rotate: "45deg" }] },
  card: { padding: 12, borderTopWidth: 1, borderColor: "#d5d5cf", backgroundColor: "#fcfcf9", gap: 10 },
  listItem: { padding: 12, minHeight: 56, borderBottomWidth: 1, borderColor: "#d5d5cf",
    backgroundColor: "#fcfcf9" },
  nav: { padding: 6, gap: 8, borderTopWidth: 1, borderColor: "#d5d5cf", backgroundColor: "#eaeae5", flexDirection: "row" },
  tab: { flex: 1 },
  notice: { color: "#59400f", backgroundColor: "#fff0cc", padding: 12, borderRadius: 12, lineHeight: 22 },
  error: { backgroundColor: "#fbe4e0", color: "#812b29" },
  provenance: { color: "#2b4862", fontWeight: "700", lineHeight: 22 },
  camera: { aspectRatio: 3 / 4, overflow: "hidden", borderRadius: 5, backgroundColor: "#272c32" },
  frame: { position: "absolute", left: "8%", right: "8%", top: "23%", bottom: "23%",
    borderWidth: 2, borderColor: "#f5f6f8", borderRadius: 10 },
  preview: { width: "100%", aspectRatio: 4 / 3, backgroundColor: "#272c32", borderRadius: 5 },
  evidence: { width: "100%", position: "relative", overflow: "hidden", borderRadius: 5, backgroundColor: "#272c32" },
  orientedPhoto: { width: "100%", height: "100%", position: "absolute", left: 0, top: 0 },
  box: { position: "absolute", borderWidth: 2, borderColor: "#ffffff" },
  boxIndex: { position: "absolute", top: 0, left: 0, backgroundColor: "#2b4862", color: "#fff", paddingHorizontal: 4 },
});
