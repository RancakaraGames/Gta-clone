using UnityEngine;

public sealed class FishingCannon : MonoBehaviour {
 public Camera viewCamera;
 public Transform barrel;
 Vector2 aimPosition;
 void Start(){aimPosition=new Vector2(Screen.width*0.5f,Screen.height*0.5f);}
 public void SetAim(Vector2 screenPosition){
  aimPosition=screenPosition;
  if(viewCamera==null||barrel==null)return;
  Ray ray=viewCamera.ScreenPointToRay(aimPosition);
  Plane plane=new Plane(Vector3.forward,Vector3.zero);
  float distance;
  if(plane.Raycast(ray,out distance)){
   Vector3 point=ray.GetPoint(distance);
   Vector3 direction=point-barrel.position;
   if(direction.sqrMagnitude>0.001f)barrel.rotation=Quaternion.FromToRotation(Vector3.up,direction.normalized);
  }
 }
 public void Fire(){
  if(viewCamera==null)return;
  Ray ray=viewCamera.ScreenPointToRay(aimPosition);
  RaycastHit hit;
  if(Physics.Raycast(ray,out hit,100f)){
   var target=hit.collider.GetComponentInParent<Fish308Target>();
   if(target!=null)target.Hit();
  }
 }
}
