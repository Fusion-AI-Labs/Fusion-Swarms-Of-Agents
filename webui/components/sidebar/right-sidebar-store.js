import { createStore } from "/js/AlpineStore.js";

const model = {
  isOpen: true,
  width: 280,

  toggle() {
    this.isOpen = !this.isOpen;
  },

  open() {
    this.isOpen = true;
  },

  close() {
    this.isOpen = false;
  }
};

export const store = createStore("rightSidebar", model);
