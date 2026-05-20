import React, { useMemo } from 'react'

export default function PortraitStage({ sourceImageUrl, job, loading }) {
  const state = useMemo(() => {
    if (loading) return 'Generating portrait…'
    if (!job) return 'No portrait job yet'
    return `${job.status.toUpperCase()} • ${job.id}`
  }, [job, loading])

  return (
    <div className="portrait-stage">
      {sourceImageUrl ? (
        <img src={sourceImageUrl} alt="Portrait source" className="portrait-image" />
      ) : (
        <div className="portrait-placeholder">Set a portrait image URL to begin</div>
      )}

      <div className="portrait-overlay">
        <div className="portrait-chip">Portrait Mode (Experimental)</div>
        <div className="portrait-state">{state}</div>
        {job?.output_url && <div className="portrait-state">Output: {job.output_url}</div>}
      </div>
    </div>
  )
}
