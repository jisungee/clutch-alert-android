
# Clutch Alarm - R8 configuration

# Preserve WorkManager worker class names and constructors
# for existing background jobs and server event uploads.
-keep,allowoptimization class com.clutchalarm.app.** extends androidx.work.ListenableWorker {
    <init>(android.content.Context, androidx.work.WorkerParameters);
}
