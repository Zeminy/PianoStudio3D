using UnityEngine;
public sealed class PianoKey : MonoBehaviour
{
    public int Midi { get; private set; }
    Color normal;
    Material material;
    float release;
    Vector3 rest;
    public void Initialize(int midi, bool black)
    {
        Midi=midi; normal=black?new Color(.035f,.04f,.05f):new Color(.95f,.94f,.9f);
        material=GetComponent<Renderer>().material; material.color=normal;rest=transform.localPosition;
    }
    public void Flash(){release=Time.unscaledTime+.16f;material.color=new Color(1,.72f,.25f);transform.localPosition=rest+Vector3.down*.08f;}
    void Update(){if(release>0 && Time.unscaledTime>=release){release=0;material.color=normal;transform.localPosition=rest;}}
}
