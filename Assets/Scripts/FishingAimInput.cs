using UnityEngine;
using UnityEngine.EventSystems;

public sealed class FishingAimInput : MonoBehaviour, IPointerDownHandler, IDragHandler {
 public FishingCannon cannon;
 public void OnPointerDown(PointerEventData eventData){if(cannon!=null)cannon.SetAim(eventData.position);}
 public void OnDrag(PointerEventData eventData){if(cannon!=null)cannon.SetAim(eventData.position);}
}
