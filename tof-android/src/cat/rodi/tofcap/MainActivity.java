package cat.rodi.tofcap;

import android.Manifest;
import android.app.Activity;
import android.content.ContentValues;
import android.content.Context;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.ImageFormat;
import android.graphics.Matrix;
import android.graphics.Rect;
import android.graphics.Typeface;
import android.hardware.camera2.CameraAccessException;
import android.hardware.camera2.CameraCaptureSession;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CameraDevice;
import android.hardware.camera2.CameraManager;
import android.hardware.camera2.CaptureRequest;
import android.hardware.camera2.params.StreamConfigurationMap;
import android.media.Image;
import android.media.ImageReader;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.HandlerThread;
import android.provider.MediaStore;
import android.text.InputType;
import android.util.Base64;
import android.util.Size;
import android.util.SizeF;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.widget.AdapterView;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Spinner;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedWriter;
import java.io.OutputStream;
import java.io.OutputStreamWriter;
import java.io.Writer;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.ShortBuffer;
import java.text.SimpleDateFormat;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Date;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.TimeZone;
import java.util.zip.GZIPOutputStream;

/**
 * Raw ToF capture (role tof, D-034): reads the phone's depth camera directly (Camera2, ImageFormat.DEPTH16),
 * WITHOUT ARCore, and saves N consecutive frames + the camera calibration as a gzipped JSON in Downloads
 * (same shape as the escaneo.html files: {dispositivo, etiqueta, camara, capturas:[{mapa}]}, formato "depth16").
 * DEPTH16 sample: bits 0-12 = range in mm, bits 13-15 = confidence (0 = 100 %, 1 = 0 %, 2..7 = 1/7..6/7).
 */
public class MainActivity extends Activity {
    private static final int DEPTH_OUTPUT = 8;      // CameraMetadata.REQUEST_AVAILABLE_CAPABILITIES_DEPTH_OUTPUT
    private static final int RAW_DEPTH = 0x1002;    // ImageFormat.RAW_DEPTH
    private static final int DEPTH_POINT_CLOUD = 0x101;

    private static class Option {
        String id; Size size; int facing;
        @Override public String toString() {
            return "cam " + id + (facing == CameraCharacteristics.LENS_FACING_BACK ? " back " : facing == CameraCharacteristics.LENS_FACING_FRONT ? " front " : " ext ")
                    + size.getWidth() + "x" + size.getHeight();
        }
    }

    private CameraManager manager;
    private HandlerThread thread;
    private Handler handler;
    private CameraDevice device;
    private CameraCaptureSession session;
    private ImageReader reader;
    private final List<Option> options = new ArrayList<>();
    private Option current;
    private int sensorOrientation = 0;

    private ImageView preview;
    private TextView live, log;
    private EditText label, note, frames;
    private Button capture;
    private Spinner spinner;

    // capture state (camera thread)
    private volatile int wanted = 0;
    private final ArrayList<short[]> grabbed = new ArrayList<>();
    private final ArrayList<Long> stamps = new ArrayList<>();
    private long lastStamp = 0;
    private double fps = 0;
    private int[] pixels;
    private Bitmap bitmap;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        manager = (CameraManager) getSystemService(Context.CAMERA_SERVICE);
        buildUi();
        if (checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.CAMERA}, 1);
        } else {
            probe();
        }
    }

    private void buildUi() {
        int pad = (int) (8 * getResources().getDisplayMetrics().density);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(pad, pad, pad, pad);
        preview = new ImageView(this);
        preview.setScaleType(ImageView.ScaleType.FIT_CENTER);
        preview.setBackgroundColor(0xFF202020);
        root.addView(preview, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT,
                (int) (getResources().getDisplayMetrics().heightPixels * 0.42)));
        live = new TextView(this);
        live.setTextSize(16);
        live.setGravity(Gravity.CENTER);
        live.setText("…");
        root.addView(live);
        spinner = new Spinner(this);
        root.addView(spinner);
        label = edit("File label: CAL01, R03_DI …", InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS);
        note = edit("Note: flat | step 12.5 | slot 8x5 | free text", InputType.TYPE_CLASS_TEXT);
        frames = edit("Frames", InputType.TYPE_CLASS_NUMBER);
        frames.setText("100");
        root.addView(label);
        root.addView(note);
        root.addView(frames);
        capture = new Button(this);
        capture.setText("CAPTURE");
        capture.setOnClickListener(new View.OnClickListener() {
            @Override public void onClick(View v) { startCapture(); }
        });
        root.addView(capture);
        log = new TextView(this);
        log.setTypeface(Typeface.MONOSPACE);
        log.setTextSize(11);
        log.setTextIsSelectable(true);
        root.addView(log);
        ScrollView scroll = new ScrollView(this);
        scroll.addView(root);
        setContentView(scroll);
    }

    private EditText edit(String hint, int type) {
        EditText e = new EditText(this);
        e.setHint(hint);
        e.setInputType(type);
        e.setSingleLine(true);
        return e;
    }

    private void say(final String s) {
        runOnUiThread(new Runnable() {
            @Override public void run() { log.append(s + "\n"); }
        });
    }

    @Override public void onRequestPermissionsResult(int code, String[] perms, int[] res) {
        if (res.length > 0 && res[0] == PackageManager.PERMISSION_GRANTED) {
            probe();
            openSelected();
        } else {
            say("Camera permission denied.");
        }
    }

    // ------------------------------------------------------------ probe: which cameras give depth?
    private void probe() {
        options.clear();
        Set<String> ids = new LinkedHashSet<>();
        try {
            ids.addAll(Arrays.asList(manager.getCameraIdList()));
        } catch (Exception e) {
            say("getCameraIdList: " + e);
        }
        say(Build.MANUFACTURER + " " + Build.MODEL + " · Android " + Build.VERSION.RELEASE + " (API " + Build.VERSION.SDK_INT + ")");
        say("listed cameras: " + ids);
        for (String id : new ArrayList<>(ids)) {  // physical cameras behind logical ones
            try {
                ids.addAll(manager.getCameraCharacteristics(id).getPhysicalCameraIds());
            } catch (Exception ignored) { }
        }
        for (int i = 0; i < 12; i++) ids.add(String.valueOf(i));  // some vendors hide ids from the list
        for (String id : ids) {
            CameraCharacteristics ch;
            try {
                ch = manager.getCameraCharacteristics(id);
            } catch (Exception e) {
                continue;
            }
            int[] caps = ch.get(CameraCharacteristics.REQUEST_AVAILABLE_CAPABILITIES);
            Integer facing = ch.get(CameraCharacteristics.LENS_FACING);
            boolean depth = false;
            if (caps != null) for (int c : caps) depth |= c == DEPTH_OUTPUT;
            StreamConfigurationMap map = ch.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP);
            StringBuilder sb = new StringBuilder("cam " + id + " facing=" + facing + " caps=" + Arrays.toString(caps));
            if (map != null) {
                sb.append("\n   formats=").append(Arrays.toString(map.getOutputFormats()));
                for (int f : new int[]{ImageFormat.DEPTH16, RAW_DEPTH, DEPTH_POINT_CLOUD}) {
                    Size[] sizes = null;
                    try {
                        sizes = map.getOutputSizes(f);
                    } catch (Exception ignored) { }
                    if (sizes == null || sizes.length == 0) continue;
                    depth = true;
                    sb.append("\n   ").append(f == ImageFormat.DEPTH16 ? "DEPTH16" : f == RAW_DEPTH ? "RAW_DEPTH" : "POINT_CLOUD").append(": ");
                    for (Size s : sizes) {
                        sb.append(s).append(" (").append(Math.round(1e9 / Math.max(1, map.getOutputMinFrameDuration(f, s)))).append(" fps) ");
                        if (f == ImageFormat.DEPTH16) {
                            Option o = new Option();
                            o.id = id;
                            o.size = s;
                            o.facing = facing == null ? -1 : facing;
                            options.add(o);
                        }
                    }
                }
            }
            if (depth) sb.append("\n   intrinsics=").append(Arrays.toString(ch.get(CameraCharacteristics.LENS_INTRINSIC_CALIBRATION)));
            say(sb.toString());
        }
        if (options.isEmpty()) {
            say("\n*** NO camera exposes DEPTH16 on this phone/firmware. ***");
            live.setText("No DEPTH16 camera");
            return;
        }
        // default: back camera, 320x240 if present (20 fps), else the largest
        int best = 0;
        long bestScore = Long.MIN_VALUE;
        for (int i = 0; i < options.size(); i++) {
            Option o = options.get(i);
            long score = (o.facing == CameraCharacteristics.LENS_FACING_BACK ? 10_000_000L : 0)
                    + (o.size.getWidth() == 320 && o.size.getHeight() == 240 ? 5_000_000L : 0)
                    + (long) o.size.getWidth() * o.size.getHeight();
            if (score > bestScore) {
                bestScore = score;
                best = i;
            }
        }
        ArrayAdapter<Option> ad = new ArrayAdapter<>(this, android.R.layout.simple_spinner_item, options);
        ad.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        spinner.setAdapter(ad);
        spinner.setSelection(best);
        spinner.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener() {
            @Override public void onItemSelected(AdapterView<?> p, View v, int pos, long idd) {
                if (options.get(pos) != current) openSelected();
            }
            @Override public void onNothingSelected(AdapterView<?> p) { }
        });
    }

    // ------------------------------------------------------------ camera
    @Override protected void onResume() {
        super.onResume();
        thread = new HandlerThread("tof");
        thread.start();
        handler = new Handler(thread.getLooper());
        if (checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) openSelected();
    }

    @Override protected void onPause() {
        closeCamera();
        thread.quitSafely();
        super.onPause();
    }

    private void closeCamera() {
        try {
            if (session != null) session.close();
        } catch (Exception ignored) { }
        try {
            if (device != null) device.close();
        } catch (Exception ignored) { }
        try {
            if (reader != null) reader.close();
        } catch (Exception ignored) { }
        session = null;
        device = null;
        reader = null;
    }

    private void openSelected() {
        if (options.isEmpty() || handler == null) return;
        int pos = Math.max(0, spinner.getSelectedItemPosition());
        final Option o = options.get(Math.min(pos, options.size() - 1));
        if (o == current && reader != null) return;  // already open / opening
        closeCamera();
        current = o;
        wanted = 0;
        try {
            Integer so = manager.getCameraCharacteristics(o.id).get(CameraCharacteristics.SENSOR_ORIENTATION);
            sensorOrientation = so == null ? 0 : so;
            final int w = o.size.getWidth(), h = o.size.getHeight();
            pixels = new int[w * h];
            bitmap = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
            reader = ImageReader.newInstance(w, h, ImageFormat.DEPTH16, 4);
            reader.setOnImageAvailableListener(new ImageReader.OnImageAvailableListener() {
                @Override public void onImageAvailable(ImageReader r) { onFrame(r, w, h); }
            }, handler);
            manager.openCamera(o.id, new CameraDevice.StateCallback() {
                @Override public void onOpened(CameraDevice d) {
                    device = d;
                    startSession();
                }
                @Override public void onDisconnected(CameraDevice d) {
                    say("camera disconnected");
                    d.close();
                }
                @Override public void onError(CameraDevice d, int error) {
                    say("camera error " + error + " opening " + o);
                    d.close();
                }
            }, handler);
            say("opening " + o + " …");
        } catch (SecurityException | CameraAccessException | IllegalArgumentException e) {
            say("openCamera " + o + ": " + e);
        }
    }

    @SuppressWarnings("deprecation")
    private void startSession() {
        try {
            final CaptureRequest.Builder req = device.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW);
            req.addTarget(reader.getSurface());
            device.createCaptureSession(Arrays.asList(reader.getSurface()), new CameraCaptureSession.StateCallback() {
                @Override public void onConfigured(CameraCaptureSession s) {
                    session = s;
                    try {
                        s.setRepeatingRequest(req.build(), null, handler);
                        say("streaming " + current);
                    } catch (Exception e) {
                        say("setRepeatingRequest: " + e);
                    }
                }
                @Override public void onConfigureFailed(CameraCaptureSession s) {
                    say("session configure FAILED for " + current);
                }
            }, handler);
        } catch (Exception e) {
            say("createCaptureSession: " + e);
        }
    }

    // ------------------------------------------------------------ frames (camera thread)
    private void onFrame(ImageReader r, int w, int h) {
        Image img;
        try {
            img = r.acquireLatestImage();
        } catch (Exception e) {
            return;
        }
        if (img == null) return;
        final short[] fr = new short[w * h];
        long t;
        try {
            Image.Plane pl = img.getPlanes()[0];
            ShortBuffer sb = pl.getBuffer().order(ByteOrder.nativeOrder()).asShortBuffer();
            int stride = pl.getRowStride() / 2;
            for (int y = 0; y < h; y++) {
                sb.position(y * stride);
                sb.get(fr, y * w, w);
            }
            t = img.getTimestamp();
        } catch (Exception e) {
            say("frame: " + e);
            return;
        } finally {
            img.close();
        }
        if (lastStamp != 0 && t > lastStamp) fps = 0.8 * fps + 0.2 * (1e9 / (t - lastStamp));
        lastStamp = t;
        // stats: centre distance (median of the central 11x11 valid samples) and share of confident pixels
        int[] c = new int[121];
        int n = 0, good = 0;
        for (int y = h / 2 - 5; y <= h / 2 + 5; y++)
            for (int x = w / 2 - 5; x <= w / 2 + 5; x++) {
                int d = fr[y * w + x] & 0x1FFF;
                if (d > 0) c[n++] = d;
            }
        Arrays.sort(c, 0, n);
        final int centre = n > 0 ? c[n / 2] : 0;
        for (int i = 0; i < fr.length; i++) {
            int d = fr[i] & 0x1FFF, conf = (fr[i] >> 13) & 7;
            boolean ok = d > 0 && conf != 1;
            if (ok) good++;
            if (!ok) {
                pixels[i] = 0xFF400000;
            } else {  // colour: ±25 mm around the centre distance (near = warm, far = cold)
                float v = Math.max(0f, Math.min(1f, (d - centre + 25) / 50f));
                int rr = (int) (255 * (1 - v)), bb = (int) (255 * v), gg = (int) (255 * (1 - Math.abs(2 * v - 1)));
                pixels[i] = 0xFF000000 | (rr << 16) | (gg << 8) | bb;
            }
        }
        final int goodPct = 100 * good / fr.length;
        int have = 0;
        final int want = wanted;
        if (want > 0) {
            grabbed.add(fr);
            stamps.add(t);
            have = grabbed.size();
            if (have >= want) {
                wanted = 0;
                final ArrayList<short[]> data = new ArrayList<>(grabbed);
                final ArrayList<Long> ts = new ArrayList<>(stamps);
                grabbed.clear();
                stamps.clear();
                final Option o = current;
                new Thread(new Runnable() {
                    @Override public void run() { save(o, data, ts); }
                }).start();
            }
        }
        final int haveF = have;
        bitmap.setPixels(pixels, 0, w, 0, 0, w, h);
        Matrix m = new Matrix();
        m.postRotate(sensorOrientation);
        final Bitmap shown = Bitmap.createBitmap(bitmap, 0, 0, w, h, m, false);
        runOnUiThread(new Runnable() {
            @Override public void run() {
                preview.setImageBitmap(shown);
                live.setText(String.format(Locale.US, "centre %d mm · valid %d %% · %.1f fps%s", centre, goodPct, fps,
                        want > 0 ? " · REC " + haveF + "/" + want + " HOLD STILL" : ""));
            }
        });
    }

    private void startCapture() {
        if (current == null || session == null) {
            say("no depth stream");
            return;
        }
        int n = 100;
        try {
            n = Math.max(1, Math.min(600, Integer.parseInt(frames.getText().toString().trim())));
        } catch (Exception ignored) { }
        final int nn = n;
        capture.setEnabled(false);
        handler.post(new Runnable() {
            @Override public void run() {
                grabbed.clear();
                stamps.clear();
                wanted = nn;
            }
        });
    }

    // ------------------------------------------------------------ save: gzipped JSON in Downloads
    private void save(Option o, List<short[]> data, List<Long> ts) {
        String name = label.getText().toString().trim().replaceAll("[^A-Za-z0-9_-]", "_");
        if (name.isEmpty()) name = "TOF";
        String stamp = new SimpleDateFormat("HHmmss", Locale.US).format(new Date());
        String file = name + "_tof_" + stamp + ".json.gz";
        try {
            int w = o.size.getWidth(), h = o.size.getHeight();
            SimpleDateFormat iso = new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss'Z'", Locale.US);
            iso.setTimeZone(TimeZone.getTimeZone("UTC"));
            JSONObject tag = new JSONObject();
            tag.put("neumatico", name);
            tag.put("rueda", "-");
            tag.put("nota", note.getText().toString().trim());
            tag.put("fecha", iso.format(new Date()));
            ContentValues v = new ContentValues();
            v.put(MediaStore.Downloads.DISPLAY_NAME, file);
            v.put(MediaStore.Downloads.MIME_TYPE, "application/gzip");
            v.put(MediaStore.Downloads.RELATIVE_PATH, "Download/");
            Uri uri = getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
            OutputStream os = getContentResolver().openOutputStream(uri);
            Writer out = new BufferedWriter(new OutputStreamWriter(new GZIPOutputStream(os, 1 << 16), "UTF-8"), 1 << 16);
            out.write("{\"dispositivo\":" + JSONObject.quote(Build.MANUFACTURER + " " + Build.MODEL + " Android " + Build.VERSION.RELEASE + " tofcap/1"));
            out.write(",\"etiqueta\":" + tag);
            out.write(",\"camara\":" + cameraJson(o));
            out.write(",\"capturas\":[");
            ByteBuffer bb = ByteBuffer.allocate(w * h * 2).order(ByteOrder.LITTLE_ENDIAN);
            for (int i = 0; i < data.size(); i++) {
                bb.clear();
                bb.asShortBuffer().put(data.get(i));
                out.write((i > 0 ? "," : "") + "{\"mapa\":{\"t\":" + ts.get(i) / 1000000.0 + ",\"ancho\":" + w + ",\"alto\":" + h
                        + ",\"raw_to_m\":0.001,\"formato\":\"depth16\",\"datos_b64\":\"");
                out.write(Base64.encodeToString(bb.array(), Base64.NO_WRAP));
                out.write("\"}}");
            }
            out.write("]}");
            out.close();
            double span = data.size() > 1 ? (ts.get(ts.size() - 1) - ts.get(0)) / 1e9 : 0;
            say(String.format(Locale.US, "SAVED Downloads/%s · %d frames %dx%d in %.1f s", file, data.size(), w, h, span));
        } catch (Exception e) {
            say("SAVE FAILED: " + e);
        }
        runOnUiThread(new Runnable() {
            @Override public void run() { capture.setEnabled(true); }
        });
    }

    private JSONObject cameraJson(Option o) throws Exception {
        CameraCharacteristics ch = manager.getCameraCharacteristics(o.id);
        JSONObject c = new JSONObject();
        c.put("id", o.id);
        c.put("facing", o.facing);
        c.put("sensor_orientation", sensorOrientation);
        c.put("intrinsics", arr(ch.get(CameraCharacteristics.LENS_INTRINSIC_CALIBRATION)));  // fx, fy, cx, cy, s
        c.put("distortion", arr(ch.get(CameraCharacteristics.LENS_DISTORTION)));
        c.put("pose_translation", arr(ch.get(CameraCharacteristics.LENS_POSE_TRANSLATION)));
        c.put("pose_rotation", arr(ch.get(CameraCharacteristics.LENS_POSE_ROTATION)));
        c.put("focal_lengths_mm", arr(ch.get(CameraCharacteristics.LENS_INFO_AVAILABLE_FOCAL_LENGTHS)));
        Rect pre = ch.get(CameraCharacteristics.SENSOR_INFO_PRE_CORRECTION_ACTIVE_ARRAY_SIZE);
        Rect act = ch.get(CameraCharacteristics.SENSOR_INFO_ACTIVE_ARRAY_SIZE);
        Size px = ch.get(CameraCharacteristics.SENSOR_INFO_PIXEL_ARRAY_SIZE);
        SizeF mm = ch.get(CameraCharacteristics.SENSOR_INFO_PHYSICAL_SIZE);
        if (pre != null) c.put("pre_correction_array", new JSONArray(new int[]{pre.left, pre.top, pre.right, pre.bottom}));
        if (act != null) c.put("active_array", new JSONArray(new int[]{act.left, act.top, act.right, act.bottom}));
        if (px != null) c.put("pixel_array", new JSONArray(new int[]{px.getWidth(), px.getHeight()}));
        if (mm != null) c.put("physical_size_mm", new JSONArray(new double[]{mm.getWidth(), mm.getHeight()}));
        Boolean excl = ch.get(CameraCharacteristics.DEPTH_DEPTH_IS_EXCLUSIVE);
        if (excl != null) c.put("depth_is_exclusive", excl.booleanValue());
        return c;
    }

    private static JSONArray arr(float[] a) throws Exception {
        JSONArray j = new JSONArray();
        if (a != null) for (float f : a) j.put((double) f);
        return j;
    }
}
