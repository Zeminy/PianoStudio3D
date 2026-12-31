using System.Collections.Generic;
using UnityEngine;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

public sealed class PianoStudio : MonoBehaviour
{
    readonly string[] pages = {"Dashboard", "Learn piano", "Song library", "Free practice", "Music theory", "My progress", "Settings"};
    readonly string[] levels = {"Beginner", "Intermediate", "Advanced", "Professional"};
    readonly Dictionary<int, PianoKey> keys = new Dictionary<int, PianoKey>();
    readonly Dictionary<int, AudioClip> clips = new Dictionary<int, AudioClip>();
    readonly string[] names = {"C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"};
    readonly string[] shortcuts = {"a","w","s","e","d","f","t","g","y","h","u","j","k","o","l"};
    Camera pianoCamera;
    int page, level, played, lessonStep, octave = 4;
    int[] exercise = {60,62,64,65,67,69,71,72};
    float volume = 0.5f;
    string last = "Play a key to begin";
    GUIStyle heading, body, menu, active, panel;
    Texture2D bg, sidebar, accent, card;
    bool mouseWasDown;
    const float Side = 210;

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Bootstrap() { if (FindFirstObjectByType<PianoStudio>() == null) new GameObject("Piano Studio").AddComponent<PianoStudio>(); }

    void Awake()
    {
        volume = PlayerPrefs.GetFloat("piano.volume", .5f);
        played = PlayerPrefs.GetInt("piano.played", 0);
        lessonStep = Mathf.Clamp(PlayerPrefs.GetInt("piano.lesson", 0), 0, exercise.Length);
        level = Mathf.Clamp(PlayerPrefs.GetInt("piano.level", 0), 0, 3);
        foreach (Camera existing in FindObjectsByType<Camera>(FindObjectsSortMode.None)) existing.gameObject.SetActive(false);
        var cameraObject = new GameObject("Piano Camera");
        pianoCamera = cameraObject.AddComponent<Camera>();
        cameraObject.AddComponent<AudioListener>();
        pianoCamera.clearFlags = CameraClearFlags.SolidColor;
        pianoCamera.backgroundColor = new Color(.08f,.11f,.16f);
        pianoCamera.orthographic = true;
        cameraObject.transform.position = new Vector3(0, 15, -15);
        cameraObject.transform.LookAt(Vector3.zero);
        var lightObject = new GameObject("Piano Light");
        var lamp = lightObject.AddComponent<Light>(); lamp.type = LightType.Directional; lamp.intensity = 1.4f;
        lightObject.transform.rotation = Quaternion.Euler(45,-30,0);
        BuildPiano();
    }

    void BuildPiano()
    {
        int white = 0;
        for (int midi = 21; midi <= 108; midi++)
        {
            int pitch = midi % 12;
            bool black = pitch == 1 || pitch == 3 || pitch == 6 || pitch == 8 || pitch == 10;
            float x = (black ? white - .5f : white) - 25.5f;
            var obj = GameObject.CreatePrimitive(PrimitiveType.Cube);
            obj.name = NoteName(midi); obj.transform.SetParent(transform);
            obj.transform.position = new Vector3(x, black ? .25f : 0, black ? .8f : 0);
            obj.transform.localScale = new Vector3(black ? .58f : .96f, black ? .32f : .3f, black ? 2.35f : 4f);
            var key = obj.AddComponent<PianoKey>(); key.Initialize(midi, black); keys.Add(midi,key);
            if (!black) white++;
        }
    }
    string NoteName(int midi) => names[midi % 12] + (midi / 12 - 1);
    bool ShowsPiano => page == 0 || page == 1 || page == 3;
    void Update()
    {
        pianoCamera.enabled = ShowsPiano;
        float side = Mathf.Min(Side, Screen.width * .28f);
        float bottom = Screen.height * .29f, height = Screen.height * .43f;
        pianoCamera.pixelRect = new Rect(side + 16, bottom, Mathf.Max(1,Screen.width-side-32), Mathf.Max(1,height));
        pianoCamera.orthographicSize = Mathf.Max(3.6f, 28f / pianoCamera.aspect);
        if (!ShowsPiano) return;
        for (int i=0;i<shortcuts.Length;i++)
        {
#if ENABLE_INPUT_SYSTEM
            var kb = Keyboard.current;
            if (kb != null && kb[(Key)System.Enum.Parse(typeof(Key),shortcuts[i].ToUpperInvariant())].wasPressedThisFrame) Play(12*(octave+1)+i);
#elif ENABLE_LEGACY_INPUT_MANAGER
            if (Input.GetKeyDown(shortcuts[i])) Play(12*(octave+1)+i);
#endif
        }
        bool down = false; Vector2 pos = Vector2.zero;
#if ENABLE_INPUT_SYSTEM
        if (Mouse.current != null) { down = Mouse.current.leftButton.isPressed; pos = Mouse.current.position.ReadValue(); }
#elif ENABLE_LEGACY_INPUT_MANAGER
        down = Input.GetMouseButton(0); pos = Input.mousePosition;
#endif
        if (down && !mouseWasDown && pianoCamera.pixelRect.Contains(pos) && Physics.Raycast(pianoCamera.ScreenPointToRay(pos), out RaycastHit hit))
        { var key = hit.collider.GetComponent<PianoKey>(); if (key != null) Play(key.Midi); }
        mouseWasDown = down;
    }
    void Play(int midi)
    {
        if (!keys.TryGetValue(midi,out PianoKey key)) return;
        key.Flash();
        if (!clips.TryGetValue(midi,out AudioClip clip))
        {
            const int rate = 22050; int count = rate * 2; float[] samples = new float[count];
            double f = 440 * System.Math.Pow(2,(midi-69)/12.0);
            for(int i=0;i<count;i++) { double t=(double)i/rate; double env=System.Math.Min(1,t/.008)*System.Math.Exp(-3*t)*(1-t/2); double phase=2*System.Math.PI*f*t; samples[i]=(float)(.45*env*(System.Math.Sin(phase)+.25*System.Math.Sin(2*phase)+.1*System.Math.Sin(3*phase))); }
            clip=AudioClip.Create(NoteName(midi),count,1,rate,false); clip.SetData(samples,0); clips.Add(midi,clip);
        }
        AudioSource.PlayClipAtPoint(clip,pianoCamera.transform.position,volume);
        last = NoteName(midi); played++;
        if(page==1 && level==0 && lessonStep<exercise.Length && midi==exercise[lessonStep]) lessonStep++;
        Save();
    }
    void Save() { PlayerPrefs.SetFloat("piano.volume",volume); PlayerPrefs.SetInt("piano.played",played); PlayerPrefs.SetInt("piano.lesson",lessonStep); PlayerPrefs.SetInt("piano.level",level); PlayerPrefs.Save(); }
    Texture2D Tex(Color c) { var t=new Texture2D(1,1);t.SetPixel(0,0,c);t.Apply();return t; }
    void Styles()
    {
        if(heading!=null)return;
        bg=Tex(new Color(.06f,.08f,.12f));sidebar=Tex(new Color(.10f,.13f,.19f));card=Tex(new Color(.14f,.18f,.24f));accent=Tex(new Color(.28f,.23f,.15f));
        heading=new GUIStyle(GUI.skin.label){fontSize=25,fontStyle=FontStyle.Bold,wordWrap=true}; heading.normal.textColor=Color.white;
        body=new GUIStyle(GUI.skin.label){fontSize=15,wordWrap=true};body.normal.textColor=new Color(.82f,.86f,.92f);
        menu=new GUIStyle(GUI.skin.button){alignment=TextAnchor.MiddleLeft,fontSize=14,padding=new RectOffset(12,8,5,5)};menu.normal.background=sidebar;menu.normal.textColor=Color.white;
        active=new GUIStyle(menu);active.normal.background=accent;active.normal.textColor=new Color(1,.83f,.48f);
        panel=new GUIStyle(GUI.skin.box);panel.normal.background=card;
    }
    void OnGUI()
    {
        Styles(); float side=Mathf.Min(Side,Screen.width*.28f), x=side+16,w=Screen.width-x-16;
        GUI.DrawTexture(new Rect(0,0,side,Screen.height),sidebar);
        GUI.Label(new Rect(12,14,side-20,70),"PIANO\nSTUDIO 3D",heading);
        for(int i=0;i<pages.Length;i++) if(GUI.Button(new Rect(8,95+i*43,side-16,38),pages[i],i==page?active:menu)) page=i;
        GUI.DrawTexture(new Rect(side,0,Screen.width-side,Screen.height*.27f),bg);
        GUI.DrawTexture(new Rect(side,Screen.height*.71f,Screen.width-side,Screen.height*.29f),bg);
        if(!ShowsPiano) GUI.DrawTexture(new Rect(side,Screen.height*.27f,Screen.width-side,Screen.height*.44f),bg);
        GUI.Label(new Rect(x,18,w,42),pages[page],heading);
        if(ShowsPiano)
        {
            string desc=page==0?"Your journey from beginner to pianist.":page==3?"Explore all 88 keys.":level==0?(lessonStep==exercise.Length?"C major scale completed!":"Play next: "+NoteName(exercise[lessonStep])):"Curriculum placeholder: lessons to be added.";
            GUI.Label(new Rect(x,63,w,55),desc,body);
            if(page==1) { int next=GUI.Toolbar(new Rect(x,119,w,32),level,levels);if(next!=level){level=next;Save();} }
            float y=Screen.height*.73f;
            GUI.Label(new Rect(x,y,w,30),"Last note: "+last+"     |     Octave: "+octave,body);
            GUI.Label(new Rect(x,y+32,w,46),"Keyboard: A W S E D F T G Y H U J K O L  (chromatic) or click any piano key.",body);
            if(GUI.Button(new Rect(x,y+80,100,32),"Octave -"))octave=Mathf.Max(1,octave-1);
            if(GUI.Button(new Rect(x+110,y+80,100,32),"Octave +"))octave=Mathf.Min(6,octave+1);
            if(page==0 && GUI.Button(new Rect(x+220,y+80,150,32),"Start learning"))page=1;
            if(page==1 && GUI.Button(new Rect(x+220,y+80,150,32),"Restart scale")){lessonStep=0;Save();}
        }
        else
        {
            switch(page)
            {
                case 2: GUI.Label(new Rect(x,85,w,120),"Song library\nTutorial catalog placeholder. Add licensed video lessons and note sequences in a later version.",body);break;
                case 4: GUI.Label(new Rect(x,85,w,200),"Notes: C D E F G A B\nC major scale: C D E F G A B C\nMajor triad: root + 4 semitones + 7 semitones\nMinor triad: root + 3 semitones + 7 semitones\nMiddle C: C4 (MIDI 60)",body);break;
                case 5: GUI.Label(new Rect(x,85,w,120),"Notes played: "+played+"\nBeginner scale: "+lessonStep+" / "+exercise.Length+"\nProgress is saved locally.",body);break;
                case 6: GUI.Label(new Rect(x,85,w,30),"Volume: "+Mathf.RoundToInt(volume*100)+"%",body);float v=GUI.HorizontalSlider(new Rect(x,125,Mathf.Min(w,350),25),volume,0,1);if(v!=volume){volume=v;Save();}break;
            }
        }
    }
}
