"use client";

import { useState } from "react";
import { RotateCcw } from "lucide-react";
import { useHousing } from "./workspace";
import { LocalDialog, PageHeading } from "./ui";

export default function Settings() {
  const { reset } = useHousing();
  const [open, setOpen] = useState(false),
    [done, setDone] = useState(false);
  return (
    <>
      <PageHeading title="Settings" />
      <section className="ht-panel ht-settings-card">
        <h2>Workspace data</h2>
        <button
          className="ht-button"
          onClick={() => {
            setOpen(true);
            setDone(false);
          }}
        >
          <RotateCcw size={16} />
          Restore defaults
        </button>
        {done && <p role="status">Defaults restored.</p>}
      </section>
      <LocalDialog
        open={open}
        onClose={() => setOpen(false)}
        title="Restore defaults?"
        description="Your local keyword and source changes will be discarded."
      >
        <div className="ht-dialog-actions">
          <button className="ht-button" onClick={() => setOpen(false)}>
            Cancel
          </button>
          <button
            className="ht-button ht-button-danger"
            onClick={() => {
              reset();
              setDone(true);
              setOpen(false);
            }}
          >
            Restore defaults
          </button>
        </div>
      </LocalDialog>
    </>
  );
}
