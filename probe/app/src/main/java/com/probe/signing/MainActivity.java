package com.probe.signing;
import android.app.Activity; import android.os.Bundle; import android.widget.TextView;
public class MainActivity extends Activity { protected void onCreate(Bundle b){ super.onCreate(b); TextView t=new TextView(this); t.setText("Probe"); setContentView(t);} }
